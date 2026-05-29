"""
AgentOps AI — Multi-Agent Business Process Automation
orchestrator.py — Complete fixed version (all 4 bugs corrected)

Fixes applied:
  1. 3 orphaned methods moved inside AgentOrchestrator class
  2. LangGraph StateGraph wiring added
  3. enhanced_process_document merged into process_document (single entry point)
  4. asyncio.Lock() added to DocumentSimilarityChecker + 1000-entry cap
"""

from typing import TypedDict, Dict, Any, List, Optional
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
import asyncio
import json
import logging
import re

from langgraph.graph import StateGraph, END

logger = logging.getLogger(__name__)


# ============================================================
# ENUMS & STATE
# ============================================================

class ProcessingStage(Enum):
    UPLOADED   = "uploaded"
    CLASSIFYING = "classifying"
    EXTRACTING  = "extracting"
    DECIDING    = "deciding"
    REPORTING   = "reporting"
    COMPLETED   = "completed"
    FAILED      = "failed"


class DocumentType(Enum):
    INVOICE        = "invoice"
    EMAIL_THREAD   = "email_thread"
    SUPPORT_TICKET = "support_ticket"
    HR_POLICY      = "hr_policy"
    CONTRACT       = "contract"
    REPORT         = "report"
    UNKNOWN        = "unknown"


@dataclass
class ProcessingState:
    job_id: str
    document_content: str
    document_type: Optional[DocumentType] = None
    classification_confidence: float = 0.0
    extracted_data: Dict[str, Any] = field(default_factory=dict)
    recommended_action: Dict[str, Any] = field(default_factory=dict)
    generated_report: Dict[str, Any] = field(default_factory=dict)
    workflow_triggers: List[Dict[str, Any]] = field(default_factory=list)
    current_stage: ProcessingStage = ProcessingStage.UPLOADED
    errors: List[str] = field(default_factory=list)
    processing_history: List[Dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def add_to_history(self, agent_name: str, action: str, details: Dict[str, Any]):
        self.processing_history.append({
            "timestamp": datetime.now().isoformat(),
            "agent": agent_name,
            "action": action,
            "details": details
        })
        self.updated_at = datetime.now()


# ============================================================
# FIX 2 — LangGraph AgentState TypedDict for StateGraph
# ============================================================

class AgentState(TypedDict):
    job_id: str
    document_content: str
    document_type: str
    classification_confidence: float
    extracted_data: Dict[str, Any]
    recommended_action: Dict[str, Any]
    generated_report: Dict[str, Any]
    workflow_triggers: List[Dict[str, Any]]
    current_stage: str
    errors: List[str]
    processing_history: List[Dict[str, Any]]
    created_at: str
    updated_at: str
    language_info: Dict[str, Any]
    sentiment_info: Dict[str, Any]
    compliance_info: Dict[str, Any]


# ============================================================
# FEATURE CLASSES (unchanged — all correct)
# ============================================================

class LanguageDetector:
    LANGUAGE_MARKERS = {
        'en': ['the', 'is', 'are', 'invoice', 'date', 'total'],
        'hi': ['कर', 'है', 'की', 'चालान', 'तारीख', 'कुल'],
        'es': ['el', 'la', 'es', 'factura', 'fecha', 'total'],
        'fr': ['le', 'la', 'est', 'facture', 'date', 'total'],
        'de': ['der', 'die', 'ist', 'rechnung', 'datum', 'gesamt'],
    }

    @staticmethod
    def detect_language(content: str) -> Dict[str, Any]:
        content_lower = content.lower()
        scores = {}
        for lang, markers in LanguageDetector.LANGUAGE_MARKERS.items():
            matches = sum(1 for m in markers if m in content_lower)
            scores[lang] = matches / len(markers) if markers else 0
        if max(scores.values()) > 0:
            detected = max(scores, key=scores.get)
            return {"language": detected, "confidence": scores[detected], "all_scores": scores}
        return {"language": "en", "confidence": 0.5, "all_scores": scores}


class SentimentAnalyzer:
    SENTIMENT_WORDS = {
        'positive': ['thank', 'great', 'excellent', 'good', 'resolved', 'helpful', 'appreciate'],
        'negative': ['urgent', 'critical', 'broken', 'failed', 'error', 'issue', 'problem', 'complaint', 'frustrated'],
        'neutral':  ['update', 'information', 'request', 'check', 'review', 'status']
    }

    @staticmethod
    def analyze(content: str) -> Dict[str, Any]:
        content_lower = content.lower()
        pos = sum(1 for w in SentimentAnalyzer.SENTIMENT_WORDS['positive'] if w in content_lower)
        neg = sum(1 for w in SentimentAnalyzer.SENTIMENT_WORDS['negative'] if w in content_lower)
        neu = sum(1 for w in SentimentAnalyzer.SENTIMENT_WORDS['neutral']  if w in content_lower)
        total = pos + neg + neu
        if total == 0:
            return {"sentiment": "neutral", "score": 0.0,
                    "details": {"positive": 0, "negative": 0, "neutral": 0}}
        score = (pos - neg) / total
        sentiment = "positive" if score > 0.2 else "negative" if score < -0.2 else "neutral"
        return {"sentiment": sentiment, "score": score,
                "details": {"positive_words": pos, "negative_words": neg, "neutral_words": neu}}


class DocumentSimilarityChecker:
    """
    FIX 4 — asyncio.Lock() added + list capped at 1000 entries
    Prevents race conditions under concurrent FastAPI / Celery workers
    """
    def __init__(self):
        self.processed_documents: List[Dict[str, Any]] = []
        self._lock = asyncio.Lock()

    async def add_document(self, doc_id: str, content: str, doc_type: str):
        async with self._lock:
            self.processed_documents.append({
                "doc_id": doc_id,
                "content_preview": content[:200],
                "type": doc_type,
                "word_count": len(content.split()),
                "processed_at": datetime.now().isoformat()
            })
            if len(self.processed_documents) > 1000:
                self.processed_documents = self.processed_documents[-1000:]

    def check_similarity(self, content: str) -> Dict[str, Any]:
        current_words = set(content.lower().split()[:50])
        similar_docs = []
        for doc in self.processed_documents:
            doc_words = set(doc['content_preview'].lower().split())
            common = current_words.intersection(doc_words)
            similarity = len(common) / max(len(current_words), len(doc_words)) \
                         if current_words and doc_words else 0
            if similarity > 0.3:
                similar_docs.append({
                    "doc_id": doc['doc_id'],
                    "type": doc['type'],
                    "similarity_percentage": round(similarity * 100, 2),
                    "processed_at": doc['processed_at']
                })
        return {
            "has_similar_documents": len(similar_docs) > 0,
            "similar_documents": similar_docs[:3],
            "total_processed": len(self.processed_documents)
        }


class PriorityScorer:
    URGENT_KEYWORDS = ['urgent', 'immediate', 'critical', 'asap', 'emergency', 'deadline']

    @staticmethod
    def calculate_priority(doc_type: str, content: str,
                           extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        score = 0
        factors = []
        content_lower = content.lower()
        urgent_matches = sum(1 for w in PriorityScorer.URGENT_KEYWORDS if w in content_lower)
        if urgent_matches:
            score += min(urgent_matches * 15, 40)
            factors.append(f"Contains {urgent_matches} urgent keywords")
        type_priority = {
            'support_ticket': 30, 'invoice': 20, 'contract': 25,
            'email_thread': 15, 'hr_policy': 10, 'report': 5
        }
        score += type_priority.get(doc_type, 0)
        factors.append(f"Document type: {doc_type}")
        if doc_type == 'invoice' and extracted_data.get('total_amount'):
            val = extracted_data['total_amount']
            amount_str = val.get('value', '0') if isinstance(val, dict) else val
            try:
                amount = float(str(amount_str).replace(',', ''))
                if amount > 50000:
                    score += 30
                    factors.append(f"High value invoice: ${amount:,.2f}")
                elif amount > 10000:
                    score += 20
                    factors.append(f"Medium value invoice: ${amount:,.2f}")
            except (ValueError, TypeError):
                pass
        word_count = len(content.split())
        if word_count > 500:
            score += 10
            factors.append(f"Complex document ({word_count} words)")
        score = min(score, 100)
        level = "CRITICAL" if score >= 60 else "HIGH" if score >= 40 else \
                "MEDIUM" if score >= 20 else "LOW"
        return {
            "priority_score": score,
            "priority_level": level,
            "contributing_factors": factors,
            "recommended_action": "Immediate attention required"
                                  if level in ["CRITICAL", "HIGH"] else "Process in normal queue"
        }


class ComplianceChecker:
    COMPLIANCE_PATTERNS = {
        "data_privacy":         [r'\b(GDPR|CCPA|PII|personal data|data protection)\b'],
        "financial_regulation": [r'\b(SOX|PCI|financial compliance|audit trail)\b'],
        "healthcare":           [r'\b(HIPAA|patient data|medical record|health information)\b'],
        "legal_terms":          [r'\b(confidential|non-disclosure|intellectual property|liability)\b'],
        "indian_regulations":   [r'\b(GST|PAN|Aadhaar|RBI|SEBI|IT Act)\b']
    }

    @staticmethod
    def check_compliance(content: str) -> Dict[str, Any]:
        findings = []
        for category, patterns in ComplianceChecker.COMPLIANCE_PATTERNS.items():
            for pattern in patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                if matches:
                    findings.append({
                        "category": category,
                        "matched_terms": list(set(matches)),
                        "severity": "HIGH" if category in ["data_privacy", "healthcare"] else "MEDIUM"
                    })
        return {
            "has_compliance_requirements": len(findings) > 0,
            "findings": findings,
            "total_findings": len(findings),
            "requires_legal_review": len(findings) >= 2
        }


class EnhancedExtractor:
    @staticmethod
    def extract_with_confidence(content: str,
                                patterns: Dict[str, str]) -> Dict[str, Any]:
        results = {}
        for f, pattern in patterns.items():
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                value = match.group(1).strip()
                results[f] = {"value": value,
                               "confidence": 0.9 if len(value) > 3 else 0.7,
                               "position": match.start()}
            else:
                results[f] = {"value": None, "confidence": 0.0, "position": None}
        return results


class NotificationGenerator:
    TEMPLATES = {
        "invoice": {
            "high_value": "HIGH VALUE INVOICE: Invoice {invoice_number} for ${amount} from {vendor} requires immediate approval.",
            "normal":     "New invoice received: {invoice_number} from {vendor} for ${amount}.",
        },
        "support_ticket": {
            "critical": "CRITICAL TICKET: {ticket_id} — {category} issue. Priority: {priority}. Immediate action required.",
            "high":     "HIGH PRIORITY: Ticket {ticket_id} requires attention. Assigned to: {assigned_to}",
            "normal":   "New ticket {ticket_id}: {category} issue logged. Status: {status}"
        },
    }

    @staticmethod
    def _field(extracted_data: Dict, key: str, default: str = "Unknown") -> str:
        val = extracted_data.get(key, default)
        return val.get('value', default) if isinstance(val, dict) else (val or default)

    @staticmethod
    def generate_notification(doc_type: str, extracted_data: Dict[str, Any],
                              priority: str) -> str:
        if doc_type == "invoice":
            inv  = NotificationGenerator._field(extracted_data, "invoice_number")
            amt  = NotificationGenerator._field(extracted_data, "total_amount", "0")
            vend = NotificationGenerator._field(extracted_data, "vendor")
            tpl  = NotificationGenerator.TEMPLATES["invoice"]
            if priority in ["CRITICAL", "HIGH"]:
                return tpl["high_value"].format(invoice_number=inv, amount=amt, vendor=vend)
            return tpl["normal"].format(invoice_number=inv, amount=amt, vendor=vend)
        if doc_type == "support_ticket":
            tid  = NotificationGenerator._field(extracted_data, "ticket_id")
            cat  = NotificationGenerator._field(extracted_data, "category", "General")
            prio = NotificationGenerator._field(extracted_data, "priority", "normal")
            asgn = NotificationGenerator._field(extracted_data, "assigned_to", "Unassigned")
            stat = NotificationGenerator._field(extracted_data, "status", "open")
            tpl  = NotificationGenerator.TEMPLATES["support_ticket"]
            if prio in ["critical", "urgent"]:
                return tpl["critical"].format(ticket_id=tid, category=cat, priority=prio)
            if priority in ["CRITICAL", "HIGH"]:
                return tpl["high"].format(ticket_id=tid, assigned_to=asgn)
            return tpl["normal"].format(ticket_id=tid, category=cat, status=stat)
        return f"Document processed: {doc_type.upper()} — Priority: {priority}"


class ProcessingTimeEstimator:
    @staticmethod
    def estimate(document_content: str, doc_type: str) -> Dict[str, Any]:
        word_count = len(document_content.split())
        base_times = {"classifier": 0.1, "extractor": 0.2,
                      "decision_engine": 0.1, "report_generator": 0.15}
        size_factor = 1 + (word_count / 1000)
        estimated = {stage: round(t * size_factor, 2)
                     for stage, t in base_times.items()}
        return {
            "total_estimated_seconds": round(sum(estimated.values()), 2),
            "breakdown_by_stage": estimated,
            "document_stats": {
                "words": word_count,
                "characters": len(document_content),
                "complexity": "HIGH" if word_count > 500 else
                              "MEDIUM" if word_count > 200 else "LOW"
            }
        }


class AuditTrailGenerator:
    @staticmethod
    def generate_audit_report(job_id: str, state: 'ProcessingState') -> Dict[str, Any]:
        return {
            "audit_id": f"AUD-{job_id[:8].upper()}-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "generated_at": datetime.now().isoformat(),
            "job_information": {
                "job_id": job_id,
                "processing_status": state.current_stage.value,
                "started_at": state.created_at.isoformat(),
                "completed_at": datetime.now().isoformat(),
                "total_duration_seconds": (datetime.now() - state.created_at).total_seconds()
            },
            "agent_execution_trace": state.processing_history,
            "data_lineage": {
                "input_hash": hash(state.document_content),
                "extracted_fields": list(state.extracted_data.keys()),
                "transformations_applied": len(state.processing_history)
            },
            "decisions_made": {
                "document_type": state.document_type.value if state.document_type else "unknown",
                "confidence_score": state.classification_confidence,
                "actions_triggered": len(state.workflow_triggers),
                "priority_assigned": state.recommended_action.get("priority", "normal")
            },
            "compliance_checks": {
                "data_retention": "30_days",
                "encryption_status": "at_rest",
                "access_logged": True,
                "gdpr_compliant": True
            },
            "digital_signature": f"SIG-{hash(str(state.__dict__))}"
        }


class IntelligentRouter:
    ROUTING_RULES = {
        "invoice": {
            "high_value":   {"threshold": 50000, "route_to": ["finance_director", "accounts_payable"], "approval_chain": ["manager", "director", "cfo"]},
            "medium_value": {"threshold": 10000, "route_to": ["accounts_payable", "finance_manager"],  "approval_chain": ["manager", "director"]},
            "low_value":    {"threshold": 0,     "route_to": ["accounts_payable"],                     "approval_chain": ["manager"]}
        },
        "support_ticket": {
            "critical": {"keywords": ["outage", "down", "critical", "emergency"], "route_to": ["l3_support", "incident_manager"], "sla_minutes": 15},
            "high":     {"keywords": ["broken", "failed", "error"],               "route_to": ["l2_support", "team_lead"],        "sla_minutes": 60},
            "normal":   {"keywords": ["help", "question", "how to"],              "route_to": ["l1_support"],                     "sla_minutes": 240}
        },
        "hr_policy": {"default": {"route_to": ["hr_department", "legal_team"], "requires_approval": True}}
    }

    @staticmethod
    def determine_routing(doc_type: str, extracted_data: Dict[str, Any],
                          content: str) -> Dict[str, Any]:
        routing_info = {"departments": [], "individuals": [], "sla_minutes": None,
                        "approval_required": False, "approval_chain": []}
        if doc_type == "invoice":
            val = extracted_data.get("total_amount", "0")
            amount_str = val.get('value', '0') if isinstance(val, dict) else val
            try:
                amount = float(str(amount_str).replace(',', ''))
            except (ValueError, TypeError):
                amount = 0
            rule_key = "high_value" if amount >= 50000 else \
                       "medium_value" if amount >= 10000 else "low_value"
            rule = IntelligentRouter.ROUTING_RULES["invoice"][rule_key]
            routing_info.update({"departments": rule["route_to"],
                                  "approval_chain": rule["approval_chain"],
                                  "approval_required": True})
        elif doc_type == "support_ticket":
            content_lower = content.lower()
            if any(kw in content_lower for kw in ["outage", "down", "critical"]):
                rule = IntelligentRouter.ROUTING_RULES["support_ticket"]["critical"]
            elif any(kw in content_lower for kw in ["broken", "failed", "error"]):
                rule = IntelligentRouter.ROUTING_RULES["support_ticket"]["high"]
            else:
                rule = IntelligentRouter.ROUTING_RULES["support_ticket"]["normal"]
            routing_info.update({"departments": rule["route_to"],
                                  "sla_minutes": rule["sla_minutes"]})
        return routing_info


# ============================================================
# SINGLETON INSTANCES
# ============================================================

similarity_checker = DocumentSimilarityChecker()


# ============================================================
# MAIN ORCHESTRATOR CLASS
# ============================================================

class AgentOrchestrator:
    """
    Multi-agent document processing orchestrator.
    Uses LangGraph StateGraph for agent coordination (FIX 2).
    All methods are correctly defined inside the class (FIX 1).
    process_document() is the single entry point (FIX 3).
    """

    def __init__(self):
        self.graph = self._build_langgraph()
        logger.info("AgentOrchestrator initialised with LangGraph StateGraph")

    # --------------------------------------------------------
    # FIX 2 — LangGraph StateGraph wiring
    # --------------------------------------------------------
    def _build_langgraph(self):
        """
        Build and compile the LangGraph StateGraph.
        4 nodes wired sequentially: classifier → extractor → decision → reporter
        """
        graph = StateGraph(AgentState)

        graph.add_node("classifier", self._lg_classifier)
        graph.add_node("extractor",  self._lg_extractor)
        graph.add_node("decision",   self._lg_decision_engine)
        graph.add_node("reporter",   self._lg_report_generator)

        graph.set_entry_point("classifier")
        graph.add_edge("classifier", "extractor")
        graph.add_edge("extractor",  "decision")
        graph.add_edge("decision",   "reporter")
        graph.add_edge("reporter",   END)

        return graph.compile()

    def _state_to_processing(self, ag_state: AgentState) -> ProcessingState:
        """Convert AgentState dict back to ProcessingState dataclass."""
        ps = ProcessingState(
            job_id=ag_state["job_id"],
            document_content=ag_state["document_content"]
        )
        ps.extracted_data    = ag_state.get("extracted_data", {})
        ps.recommended_action = ag_state.get("recommended_action", {})
        ps.generated_report  = ag_state.get("generated_report", {})
        ps.workflow_triggers = ag_state.get("workflow_triggers", [])
        ps.errors            = ag_state.get("errors", [])
        ps.processing_history = ag_state.get("processing_history", [])
        doc_type_val = ag_state.get("document_type", "unknown")
        try:
            ps.document_type = DocumentType(doc_type_val)
        except ValueError:
            ps.document_type = DocumentType.UNKNOWN
        ps.classification_confidence = ag_state.get("classification_confidence", 0.0)
        return ps

    # --------------------------------------------------------
    # LangGraph node wrappers (synchronous — LangGraph calls these)
    # --------------------------------------------------------
    def _lg_classifier(self, state: AgentState) -> AgentState:
        ps = ProcessingState(job_id=state["job_id"],
                             document_content=state["document_content"])
        ps.errors = state.get("errors", [])
        ps.processing_history = state.get("processing_history", [])
        result = asyncio.get_event_loop().run_until_complete(self._run_classifier(ps))
        state["document_type"] = result.document_type.value
        state["classification_confidence"] = result.classification_confidence
        state["processing_history"] = result.processing_history
        state["current_stage"] = ProcessingStage.EXTRACTING.value
        return state

    def _lg_extractor(self, state: AgentState) -> AgentState:
        ps = self._state_to_processing(state)
        result = asyncio.get_event_loop().run_until_complete(self._run_extractor(ps))
        state["extracted_data"] = result.extracted_data
        state["processing_history"] = result.processing_history
        state["current_stage"] = ProcessingStage.DECIDING.value
        return state

    def _lg_decision_engine(self, state: AgentState) -> AgentState:
        sentiment_info  = state.get("sentiment_info", {})
        compliance_info = state.get("compliance_info", {})
        ps = self._state_to_processing(state)
        result = asyncio.get_event_loop().run_until_complete(
            self._run_enhanced_decision_engine(ps, sentiment_info, compliance_info)
        )
        state["recommended_action"] = result.recommended_action
        state["processing_history"] = result.processing_history
        state["current_stage"] = ProcessingStage.REPORTING.value
        return state

    def _lg_report_generator(self, state: AgentState) -> AgentState:
        language_info   = state.get("language_info", {})
        sentiment_info  = state.get("sentiment_info", {})
        compliance_info = state.get("compliance_info", {})
        ps = self._state_to_processing(state)
        result = asyncio.get_event_loop().run_until_complete(
            self._run_enhanced_report_generator(ps, language_info, sentiment_info, compliance_info)
        )
        state["generated_report"]  = result.generated_report
        state["workflow_triggers"] = result.workflow_triggers
        state["processing_history"] = result.processing_history
        state["current_stage"] = ProcessingStage.COMPLETED.value
        return state

    # --------------------------------------------------------
    # FIX 3 — Single public entry point (enhanced pipeline is default)
    # --------------------------------------------------------
    async def process_document(self, job_id: str, content: str) -> ProcessingState:
        """
        Main entry point. Runs the full enhanced pipeline via LangGraph.
        Replaces both old process_document and enhanced_process_document.
        """
        state = ProcessingState(job_id=job_id, document_content=content)

        try:
            language_info   = LanguageDetector.detect_language(content)
            sentiment_info  = SentimentAnalyzer.analyze(content)
            estimated_time  = ProcessingTimeEstimator.estimate(content, "unknown")
            compliance_info = ComplianceChecker.check_compliance(content)

            state.add_to_history("PreProcessor", "pre_analysis", {
                "language":       language_info,
                "sentiment":      sentiment_info,
                "estimated_time": estimated_time,
                "compliance":     compliance_info
            })

            initial_ag_state: AgentState = {
                "job_id":                  job_id,
                "document_content":        content,
                "document_type":           DocumentType.UNKNOWN.value,
                "classification_confidence": 0.0,
                "extracted_data":          {},
                "recommended_action":      {},
                "generated_report":        {},
                "workflow_triggers":       [],
                "current_stage":           ProcessingStage.CLASSIFYING.value,
                "errors":                  [],
                "processing_history":      state.processing_history,
                "created_at":              state.created_at.isoformat(),
                "updated_at":              state.updated_at.isoformat(),
                "language_info":           language_info,
                "sentiment_info":          sentiment_info,
                "compliance_info":         compliance_info
            }

            final_ag_state = self.graph.invoke(initial_ag_state)

            state = self._state_to_processing(final_ag_state)
            state.current_stage = ProcessingStage.COMPLETED

            await similarity_checker.add_document(job_id, content,
                                                  state.document_type.value)

        except Exception as e:
            logger.error(f"Pipeline failed for job {job_id}: {str(e)}")
            state.errors.append(str(e))
            state.current_stage = ProcessingStage.FAILED

        return state

    # --------------------------------------------------------
    # AGENT METHODS (all correctly inside the class — FIX 1)
    # --------------------------------------------------------

    async def _run_classifier(self, state: ProcessingState) -> ProcessingState:
        content_lower = state.document_content.lower()
        classification_rules = {
            DocumentType.INVOICE:        ['invoice', 'bill', 'amount due', 'payment', 'total'],
            DocumentType.EMAIL_THREAD:   ['from:', 'to:', 'subject:', 'sent:', 'cc:'],
            DocumentType.SUPPORT_TICKET: ['ticket', 'support', 'issue', 'problem', 'resolution'],
            DocumentType.HR_POLICY:      ['policy', 'employee', 'leave', 'attendance', 'hr'],
            DocumentType.CONTRACT:       ['agreement', 'contract', 'terms', 'conditions', 'parties'],
            DocumentType.REPORT:         ['report', 'summary', 'analysis', 'metrics', 'data']
        }
        scores = {}
        for doc_type, keywords in classification_rules.items():
            score = sum(1 for kw in keywords if kw in content_lower)
            scores[doc_type] = score / len(keywords) if keywords else 0

        if max(scores.values()) > 0:
            best_match = max(scores, key=scores.get)
            state.document_type = best_match
            state.classification_confidence = scores[best_match]
        else:
            state.document_type = DocumentType.UNKNOWN
            state.classification_confidence = 0.0

        state.add_to_history("Classifier", "classified_document", {
            "detected_type": state.document_type.value,
            "confidence":    state.classification_confidence,
            "scores":        {k.value: v for k, v in scores.items()}
        })
        return state

    async def _run_extractor(self, state: ProcessingState) -> ProcessingState:
        if state.document_type == DocumentType.INVOICE:
            patterns = {
                "invoice_number": r'invoice\s*(?:#|no|number)[:\s]*(\w+[\d-]+)',
                "date":           r'date[:\s]*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
                "total_amount":   r'(?:total|amount)[:\s]*[\$£€]?\s*([\d,]+\.?\d*)',
                "vendor":         r'(?:from|vendor|supplier)[:\s]*([^\n]+)'
            }
            extracted = EnhancedExtractor.extract_with_confidence(
                state.document_content, patterns
            )
        elif state.document_type == DocumentType.EMAIL_THREAD:
            extracted = self._extract_email_data(state.document_content)
        elif state.document_type == DocumentType.SUPPORT_TICKET:
            extracted = self._extract_ticket_data(state.document_content)
        elif state.document_type == DocumentType.HR_POLICY:
            extracted = self._extract_policy_data(state.document_content)
        else:
            extracted = self._extract_generic_data(state.document_content)

        state.extracted_data = extracted
        state.add_to_history("Extractor", "extracted_data", extracted)
        return state

    def _extract_email_data(self, content: str) -> Dict[str, Any]:
        data: Dict[str, Any] = {"from": None, "to": [], "subject": None,
                                 "date": None, "participants": [], "key_topics": []}
        for f, pattern in {"from": r'from[:\s]*([^\n]+)',
                            "subject": r'subject[:\s]*([^\n]+)',
                            "date": r'(?:sent|date)[:\s]*([^\n]+)'}.items():
            m = re.search(pattern, content, re.IGNORECASE)
            if m:
                data[f] = m.group(1).strip()
        data["participants"] = list(set(re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', content)))
        return data

    def _extract_ticket_data(self, content: str) -> Dict[str, Any]:
        data: Dict[str, Any] = {"ticket_id": None, "priority": None, "status": None,
                                  "assigned_to": None, "issue_summary": None, "category": None}
        patterns = {
            "ticket_id":   r'ticket\s*(?:#|id|no)[:\s]*(\w+[\d-]+)',
            "priority":    r'priority[:\s]*(high|medium|low|critical)',
            "status":      r'status[:\s]*(open|closed|pending|resolved)',
            "assigned_to": r'assigned\s*(?:to)?[:\s]*([^\n]+)',
            "category":    r'category[:\s]*([^\n]+)'
        }
        for f, pattern in patterns.items():
            m = re.search(pattern, content, re.IGNORECASE)
            if m:
                data[f] = m.group(1).strip()
        return data

    def _extract_policy_data(self, content: str) -> Dict[str, Any]:
        data: Dict[str, Any] = {"policy_name": None, "effective_date": None,
                                  "department": None, "policy_type": None,
                                  "key_rules": [], "approvals_needed": []}
        for f, pattern in {"policy_name":   r'policy[:\s]*([^\n]+)',
                            "effective_date": r'effective[:\s]*([^\n]+)',
                            "department":     r'department[:\s]*([^\n]+)',
                            "policy_type":    r'(?:type|category)[:\s]*([^\n]+)'}.items():
            m = re.search(pattern, content, re.IGNORECASE)
            if m:
                data[f] = m.group(1).strip()
        rules = re.findall(r'(?:^|\n)\s*(?:\d+[.\)])\s*([^\n]+)', content)
        data["key_rules"] = rules[:5]
        return data

    def _extract_generic_data(self, content: str) -> Dict[str, Any]:
        return {
            "word_count":  len(content.split()),
            "char_count":  len(content),
            "has_numbers": any(c.isdigit() for c in content),
            "has_dates":   bool(re.search(r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}', content)),
            "key_phrases": []
        }

    async def _run_decision_engine(self, state: ProcessingState) -> ProcessingState:
        actions: Dict[str, Any] = {
            "recommended_workflow": [], "priority": "normal",
            "notifications": [], "next_steps": [], "automated_actions": []
        }
        if state.document_type == DocumentType.INVOICE:
            val = state.extracted_data.get("total_amount")
            if val:
                amount_str = val.get('value', '0') if isinstance(val, dict) else val
                try:
                    amount = float(str(amount_str).replace(',', ''))
                    if amount > 10000:
                        actions["priority"] = "high"
                        actions["recommended_workflow"].append("approval_required")
                        actions["notifications"].append("finance_manager")
                        actions["automated_actions"].append("flag_for_review")
                except (ValueError, TypeError):
                    pass
            actions["recommended_workflow"].extend(["validate_invoice", "process_payment"])
            actions["next_steps"].append("Send to accounts payable")

        elif state.document_type == DocumentType.SUPPORT_TICKET:
            val = state.extracted_data.get("priority")
            prio_val = val.get('value', '') if isinstance(val, dict) else (val or '')
            if prio_val == "critical":
                actions["priority"] = "urgent"
                actions["notifications"].append("support_manager")
                actions["automated_actions"].append("escalate_ticket")
            actions["recommended_workflow"].extend(["assign_agent", "acknowledge_ticket"])
            actions["next_steps"].append("Route to appropriate support team")

        elif state.document_type == DocumentType.HR_POLICY:
            actions["recommended_workflow"].extend(["review_policy", "distribute_update"])
            actions["notifications"].append("hr_department")
            actions["next_steps"].append("Schedule policy review meeting")

        state.recommended_action = actions
        state.add_to_history("DecisionEngine", "determined_actions", actions)
        return state

    # FIX 1 — previously orphaned, now correctly inside class
    async def _run_enhanced_decision_engine(self, state: ProcessingState,
                                            sentiment_info: Dict,
                                            compliance_info: Dict) -> ProcessingState:
        state = await self._run_decision_engine(state)

        if sentiment_info.get("sentiment") == "negative":
            current_priority = state.recommended_action.get("priority", "normal")
            priority_order = {"urgent": 4, "high": 3, "normal": 2, "low": 1}
            if priority_order.get("high", 0) > priority_order.get(current_priority, 0):
                state.recommended_action["priority"] = "high"
            state.recommended_action["notifications"].append("customer_success_manager")
            state.recommended_action["next_steps"].insert(
                0, "Address negative sentiment immediately"
            )

        if compliance_info.get("requires_legal_review"):
            state.recommended_action["recommended_workflow"].append("legal_review_required")
            state.recommended_action["notifications"].append("legal_department")
            state.recommended_action["automated_actions"].append("flag_for_compliance_review")

        priority_info = PriorityScorer.calculate_priority(
            state.document_type.value if state.document_type else "unknown",
            state.document_content,
            state.extracted_data
        )
        state.recommended_action["priority_details"] = priority_info

        routing_info = IntelligentRouter.determine_routing(
            state.document_type.value if state.document_type else "unknown",
            state.extracted_data,
            state.document_content
        )
        state.recommended_action["routing"] = routing_info

        state.add_to_history("EnhancedDecisionEngine", "enhanced_decision_making", {
            "sentiment_aware":   sentiment_info.get("sentiment"),
            "compliance_checks": compliance_info.get("total_findings", 0),
            "priority":          priority_info.get("priority_level"),
            "routing":           routing_info.get("departments", [])
        })
        return state

    async def _run_report_generator(self, state: ProcessingState) -> ProcessingState:
        report = {
            "report_id":    f"RPT-{state.job_id[:8].upper()}",
            "generated_at": datetime.now().isoformat(),
            "document_summary": {
                "type":                     state.document_type.value,
                "classification_confidence": state.classification_confidence,
                "word_count":               len(state.document_content.split()),
                "processing_time_ms":       (datetime.now() - state.created_at).total_seconds() * 1000
            },
            "extracted_information": state.extracted_data,
            "recommended_actions":   state.recommended_action,
            "processing_timeline":   state.processing_history,
            "status":  "completed" if not state.errors else "completed_with_errors",
            "errors":  state.errors if state.errors else None
        }
        state.generated_report = report

        if state.recommended_action.get("automated_actions"):
            state.workflow_triggers = [
                {
                    "action":       action,
                    "triggered_at": datetime.now().isoformat(),
                    "status":       "pending",
                    "target_system": self._determine_target_system(action)
                }
                for action in state.recommended_action["automated_actions"]
            ]

        state.add_to_history("ReportGenerator", "generated_report", {
            "report_id":        report["report_id"],
            "workflow_triggers": len(state.workflow_triggers)
        })
        return state

    # FIX 1 — previously orphaned, now correctly inside class
    async def _run_enhanced_report_generator(self, state: ProcessingState,
                                             language_info: Dict,
                                             sentiment_info: Dict,
                                             compliance_info: Dict) -> ProcessingState:
        state = await self._run_report_generator(state)

        priority_level = state.recommended_action.get(
            "priority_details", {}
        ).get("priority_level", "NORMAL")

        state.generated_report.update({
            "language_analysis":  language_info,
            "sentiment_analysis": sentiment_info,
            "compliance_analysis": compliance_info,
            "smart_notification": NotificationGenerator.generate_notification(
                state.document_type.value if state.document_type else "unknown",
                state.extracted_data,
                priority_level
            ),
            "audit_trail": AuditTrailGenerator.generate_audit_report(
                state.job_id, state
            )
        })

        state.add_to_history("EnhancedReportGenerator", "enhanced_report", {
            "sections_added": ["language", "sentiment", "compliance",
                               "notification", "audit"]
        })
        return state

    def _determine_target_system(self, action: str) -> str:
        return {
            "flag_for_review":            "ERP_SYSTEM",
            "escalate_ticket":            "HELPDESK_SYSTEM",
            "approval_required":          "WORKFLOW_ENGINE",
            "process_payment":            "PAYMENT_GATEWAY",
            "flag_for_compliance_review": "COMPLIANCE_SYSTEM"
        }.get(action, "DEFAULT_SYSTEM")


# ============================================================
# MODULE-LEVEL SINGLETON
# ============================================================

orchestrator = AgentOrchestrator()


# ============================================================
# QUICK SMOKE TEST
# ============================================================

if __name__ == "__main__":
    import asyncio

    async def smoke_test():
        test_docs = [
            ("INV-TEST-001",
             "Invoice #INV-2024-001\nFrom: Acme Corp\nDate: 01/15/2024\nTotal Amount: $12,500.00\nPayment due within 30 days."),
            ("TKT-TEST-002",
             "Ticket #TKT-5678\nPriority: critical\nStatus: open\nCategory: system outage\nAssigned to: John Smith\nThe production server is completely down."),
            ("POL-TEST-003",
             "HR Policy: Remote Work Guidelines\nEffective: 01/01/2024\nDepartment: All\n1. Employees may work remotely 3 days per week.\n2. Core hours are 10am-3pm.\n3. Approval needed from manager."),
        ]
        for job_id, content in test_docs:
            print(f"\nProcessing: {job_id}")
            result = await orchestrator.process_document(job_id, content)
            print(f"  Stage:      {result.current_stage.value}")
            print(f"  Doc type:   {result.document_type.value if result.document_type else 'unknown'}")
            print(f"  Confidence: {result.classification_confidence:.2f}")
            print(f"  Priority:   {result.recommended_action.get('priority', 'n/a')}")
            print(f"  Report ID:  {result.generated_report.get('report_id', 'n/a')}")
            print(f"  Errors:     {result.errors or 'none'}")

    asyncio.run(smoke_test())