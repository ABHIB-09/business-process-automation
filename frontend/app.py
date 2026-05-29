import streamlit as st
import requests
import time
from datetime import datetime
import pandas as pd
import json

st.set_page_config(
    page_title="Enterprise Document Processing System",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Professional styling
st.markdown("""
<style>
    /* Main Typography */
    .main-header {
        font-size: 2.2rem;
        color: #1a1a2e;
        text-align: center;
        margin-bottom: 0.5rem;
        font-weight: 700;
        letter-spacing: -0.5px;
    }
    .sub-header {
        font-size: 1rem;
        color: #6c757d;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: 400;
    }
    
    /* Cards */
    .agent-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 20px;
        margin: 10px 0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        transition: all 0.2s ease;
    }
    .agent-card:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        border-color: #2563eb;
    }
    
    /* Status Indicators */
    .status-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 4px;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .status-active {
        background-color: #dbeafe;
        color: #1e40af;
    }
    .status-completed {
        background-color: #dcfce7;
        color: #166534;
    }
    .status-pending {
        background-color: #fef3c7;
        color: #92400e;
    }
    .status-failed {
        background-color: #fee2e2;
        color: #991b1b;
    }
    
    /* Info Boxes */
    .info-box {
        background-color: #f8fafc;
        border-left: 4px solid #2563eb;
        padding: 16px;
        margin: 12px 0;
        border-radius: 0 8px 8px 0;
    }
    .warning-box {
        background-color: #fffbeb;
        border-left: 4px solid #f59e0b;
        padding: 16px;
        margin: 12px 0;
        border-radius: 0 8px 8px 0;
    }
    .success-box {
        background-color: #f0fdf4;
        border-left: 4px solid #16a34a;
        padding: 16px;
        margin: 12px 0;
        border-radius: 0 8px 8px 0;
    }
    
    /* Trace Timeline */
    .trace-entry {
        background-color: #f8fafc;
        border-radius: 6px;
        padding: 12px 16px;
        margin: 6px 0;
        font-family: 'SF Mono', 'Consolas', monospace;
        font-size: 0.88em;
        border: 1px solid #e2e8f0;
    }
    
    /* Metrics */
    .metric-container {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 20px;
        text-align: center;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 4px 4px 0 0;
        padding: 10px 20px;
        font-weight: 500;
    }
    
    /* Buttons */
    .stButton > button {
        border-radius: 6px;
        font-weight: 500;
        letter-spacing: 0.3px;
    }
    
    /* New: Highlight text */
    .highlight {
        background-color: #fef08a;
        padding: 2px 4px;
        border-radius: 2px;
    }
    
    /* New: Export button */
    .export-btn {
        display: inline-block;
        padding: 6px 16px;
        background-color: #2563eb;
        color: white;
        border-radius: 4px;
        text-decoration: none;
        font-size: 0.9em;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown('<h1 class="main-header">Enterprise Document Processing System</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Multi-Agent Architecture | Real-Time Processing | Intelligent Automation</p>', unsafe_allow_html=True)

API_BASE_URL = "http://localhost:8000"

# Sidebar
with st.sidebar:
    st.markdown("### System Panel")
    
    try:
        health = requests.get(f"{API_BASE_URL}/health", timeout=2)
        health_data = health.json()
        st.markdown(f"""
        <div class="success-box" style="padding:12px;">
            <b>System Status:</b> Operational<br>
            <b>Active Jobs:</b> {health_data.get('active_jobs', 0)}<br>
            <b>Completed:</b> {health_data.get('completed_jobs', 0)}
        </div>
        """, unsafe_allow_html=True)
    except:
        st.markdown("""
        <div class="warning-box" style="padding:12px;">
            <b>System Status:</b> Offline<br>
            <span style="color:#92400e;">Start FastAPI server to connect</span>
        </div>
        """, unsafe_allow_html=True)
    
    st.divider()
    
    page = st.radio(
        "Navigation",
        ["Document Processing", "Processing Dashboard", "Live Agent Monitor", "System Architecture", "Analytics", "Batch Processing", "Search & Export"]
    )

# ============================================================
# PAGE 1: DOCUMENT PROCESSING (EXISTING - UNCHANGED)
# ============================================================
if page == "Document Processing":
    st.header("Document Processing")
    st.caption("Upload business documents for automated classification, extraction, and workflow processing")
    
    tab1, tab2, tab3 = st.tabs(["Upload & Process", "Sample Documents", "Processing Guide"])
    
    with tab1:
        col1, col2 = st.columns([2, 1])
        
        with col1:
            uploaded_file = st.file_uploader(
                "Select document to process",
                type=['pdf', 'docx', 'txt', 'csv', 'xlsx'],
                help="Supported formats: PDF, DOCX, TXT, CSV, XLSX"
            )
            
            if uploaded_file:
                file_size_kb = uploaded_file.size / 1024
                st.markdown(f"""
                <div class="info-box">
                    <b>File Ready:</b> {uploaded_file.name}<br>
                    <b>Size:</b> {file_size_kb:.1f} KB | <b>Type:</b> {uploaded_file.name.split('.')[-1].upper()}
                </div>
                """, unsafe_allow_html=True)
                
                if st.button("Process Document", type="primary", use_container_width=True):
                    with st.spinner("Processing document through agent pipeline..."):
                        try:
                            files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
                            response = requests.post(f"{API_BASE_URL}/upload", files=files, timeout=30)
                            
                            if response.status_code == 200:
                                result = response.json()
                                st.session_state['current_job'] = result['job_id']
                                
                                st.success(f"Document accepted. Job ID: {result['job_id']}")
                                
                                time.sleep(1.5)
                                status_resp = requests.get(f"{API_BASE_URL}/job/{result['job_id']}/status")
                                job_status = status_resp.json()
                                
                                st.markdown(f"""
                                <div class="status-badge status-{'completed' if job_status['status'] == 'completed' else 'active'}">
                                    Status: {job_status['status'].upper()}
                                </div>
                                """, unsafe_allow_html=True)
                                
                                results_resp = requests.get(f"{API_BASE_URL}/job/{result['job_id']}/results")
                                if results_resp.status_code == 200:
                                    results = results_resp.json()
                                    
                                    # Results Dashboard
                                    st.divider()
                                    st.subheader("Processing Results")
                                    
                                    # Quick metrics
                                    m1, m2, m3, m4 = st.columns(4)
                                    with m1:
                                        doc_type = results.get('document_type', 'Unknown')
                                        st.metric("Document Type", doc_type.replace('_', ' ').title())
                                    with m2:
                                        confidence = results.get('confidence', 0) * 100
                                        st.metric("Confidence Score", f"{confidence:.1f}%")
                                    with m3:
                                        priority = results.get('recommended_actions', {}).get('priority_details', {}).get('priority_level', 'N/A')
                                        st.metric("Priority Level", priority)
                                    with m4:
                                        actions_count = len(results.get('recommended_actions', {}).get('recommended_workflow', []))
                                        st.metric("Actions Required", actions_count)
                                    
                                    # Extracted Data
                                    st.markdown("#### Extracted Information")
                                    extracted = results.get('extracted_data', {})
                                    if extracted:
                                        st.json(extracted)
                                    else:
                                        st.info("No structured data extracted")
                                    
                                    # Recommended Actions
                                    st.markdown("#### Recommended Workflow Actions")
                                    actions = results.get('recommended_actions', {})
                                    
                                    if actions.get('recommended_workflow'):
                                        for action in actions['recommended_workflow']:
                                            st.markdown(f"- {action.replace('_', ' ').title()}")
                                    
                                    if actions.get('notifications'):
                                        st.markdown("**Notifications:**")
                                        for notif in actions['notifications']:
                                            st.markdown(f"- Alert: {notif.replace('_', ' ').title()}")
                                    
                                    # Sentiment & Compliance
                                    if results.get('report', {}).get('sentiment_analysis'):
                                        st.divider()
                                        st.markdown("#### Advanced Analysis")
                                        s1, s2 = st.columns(2)
                                        
                                        with s1:
                                            sentiment = results['report'].get('sentiment_analysis', {})
                                            st.markdown(f"""
                                            <div class="info-box">
                                                <b>Sentiment Analysis</b><br>
                                                Sentiment: <b>{sentiment.get('sentiment', 'N/A').upper()}</b><br>
                                                Score: {sentiment.get('score', 0):.2f}
                                            </div>
                                            """, unsafe_allow_html=True)
                                        
                                        with s2:
                                            compliance = results['report'].get('compliance_analysis', {})
                                            st.markdown(f"""
                                            <div class="{'warning-box' if compliance.get('requires_legal_review') else 'success-box'}">
                                                <b>Compliance Check</b><br>
                                                Findings: {compliance.get('total_findings', 0)}<br>
                                                Legal Review: {'Required' if compliance.get('requires_legal_review') else 'Not Required'}
                                            </div>
                                            """, unsafe_allow_html=True)
                            else:
                                st.error(f"Processing failed: {response.text}")
                        except Exception as e:
                            st.error(f"Connection error: {str(e)}")
        
        with col2:
            st.markdown("""
            <div class="agent-card">
                <h4>Processing Pipeline</h4>
                <p style="color:#6c757d;font-size:0.9em;">4 specialized agents process each document sequentially</p>
                <hr>
                <p><b>1. Classifier</b><br><span style="color:#6c757d;font-size:0.85em;">Document type identification</span></p>
                <p><b>2. Extractor</b><br><span style="color:#6c757d;font-size:0.85em;">Key data extraction</span></p>
                <p><b>3. Decision Engine</b><br><span style="color:#6c757d;font-size:0.85em;">Workflow determination</span></p>
                <p><b>4. Report Generator</b><br><span style="color:#6c757d;font-size:0.85em;">Output & triggers</span></p>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("""
            <div class="agent-card">
                <h4>Processing Features</h4>
                <ul style="font-size:0.9em;color:#4a5568;">
                    <li>Multi-language detection</li>
                    <li>Sentiment analysis</li>
                    <li>Compliance checking</li>
                    <li>Priority scoring</li>
                    <li>Intelligent routing</li>
                    <li>Audit trail generation</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
    
    with tab2:
        st.markdown("#### Download sample documents for testing")
        
        c1, c2, c3, c4 = st.columns(4)
        
        with c1:
            sample_invoice = """INVOICE #INV-2026-0891
Date: 27/05/2026
Total Amount: $45,000.00
Vendor: TechSolutions India Pvt Ltd
Description: Annual Cloud Infrastructure Support
Payment Terms: Net 30"""
            st.download_button("Download Invoice Sample", sample_invoice, "invoice_sample.txt", "text/plain", use_container_width=True)
        
        with c2:
            sample_ticket = """SUPPORT TICKET #TKT-2026-4567
Priority: HIGH
Status: OPEN
Category: System Outage
Assigned To: Rajesh Kumar
Issue: Production payment gateway down
Impact: 200+ customers affected"""
            st.download_button("Download Ticket Sample", sample_ticket, "ticket_sample.txt", "text/plain", use_container_width=True)
        
        with c3:
            sample_email = """From: director@enterprise.com
To: procurement@enterprise.com
CC: finance@enterprise.com
Subject: Vendor Contract Renewal - Q3 2026
Sent: 27/05/2026 10:30 AM
Please process the contract renewal for IT infrastructure vendor."""
            st.download_button("Download Email Sample", sample_email, "email_sample.txt", "text/plain", use_container_width=True)
        
        with c4:
            sample_policy = """HR POLICY: Remote Work Guidelines 2026
Effective Date: 01/06/2026
Department: All Departments
Policy Type: Work From Home
1. Remote work up to 3 days per week
2. Core hours: 10:00 AM to 4:00 PM IST
3. VPN connection mandatory"""
            st.download_button("Download Policy Sample", sample_policy, "policy_sample.txt", "text/plain", use_container_width=True)
    
    with tab3:
        st.markdown("""
        #### How Documents Are Processed
        
        <div class="info-box">
        <b>Step 1: Upload</b><br>
        Select any business document in PDF, DOCX, TXT, CSV, or XLSX format.
        </div>
        
        <div class="info-box">
        <b>Step 2: Classification</b><br>
        The Classifier agent analyzes content patterns to identify document type.
        </div>
        
        <div class="info-box">
        <b>Step 3: Extraction</b><br>
        The Extractor agent pulls structured data specific to the document type.
        </div>
        
        <div class="info-box">
        <b>Step 4: Decision Making</b><br>
        The Decision Engine applies business rules and determines workflow actions.
        </div>
        
        <div class="info-box">
        <b>Step 5: Reporting</b><br>
        The Report Generator creates structured output and triggers workflows.
        </div>
        """, unsafe_allow_html=True)

# ============================================================
# PAGE 2: PROCESSING DASHBOARD (EXISTING - UNCHANGED)
# ============================================================
elif page == "Processing Dashboard":
    st.header("Processing Dashboard")
    st.caption("Real-time monitoring of document processing jobs")
    
    if 'current_job' in st.session_state:
        job_id = st.session_state['current_job']
        
        try:
            status = requests.get(f"{API_BASE_URL}/job/{job_id}/status").json()
            results = requests.get(f"{API_BASE_URL}/job/{job_id}/results").json()
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Job ID", job_id[:12] + "...")
            with col2:
                status_val = status.get('status', 'unknown')
                badge_class = f"status-{status_val}" if status_val in ['completed', 'failed'] else "status-active"
                st.markdown(f'<div class="status-badge {badge_class}">{status_val.upper()}</div>', unsafe_allow_html=True)
            with col3:
                st.metric("Current Stage", status.get('current_stage', 'N/A').replace('_', ' ').title())
            with col4:
                st.metric("Processing Time", f"{status.get('processing_time_seconds', 0):.2f}s")
            
            st.divider()
            st.subheader("Agent Pipeline Status")
            
            stages_data = [
                ("Classifier", "classifying", "Document type identification"),
                ("Extractor", "extracting", "Key data extraction"),
                ("Decision Engine", "deciding", "Workflow determination"),
                ("Report Generator", "reporting", "Output generation")
            ]
            
            current_stage = status.get('current_stage', '').lower()
            cols = st.columns(4)
            
            for i, (col, (name, stage_key, desc)) in enumerate(zip(cols, stages_data)):
                stage_order = ["classifying", "extracting", "deciding", "reporting"]
                current_idx = stage_order.index(current_stage) if current_stage in stage_order else -1
                
                if i < current_idx:
                    badge = "status-completed"
                    symbol = "COMPLETED"
                elif i == current_idx:
                    badge = "status-active"
                    symbol = "IN PROGRESS"
                else:
                    badge = "status-pending"
                    symbol = "PENDING"
                
                with col:
                    st.markdown(f"""
                    <div class="metric-container">
                        <div class="status-badge {badge}">{symbol}</div>
                        <h4 style="margin-top:12px;">{name}</h4>
                        <p style="color:#6c757d;font-size:0.85em;">{desc}</p>
                    </div>
                    """, unsafe_allow_html=True)
            
            if status.get('status') == 'completed':
                st.divider()
                st.subheader("Processing Report")
                
                report = results.get('report', {})
                
                rt1, rt2 = st.columns(2)
                with rt1:
                    st.markdown(f"""
                    <div class="info-box">
                        <b>Report ID:</b> {report.get('report_id', 'N/A')}<br>
                        <b>Generated:</b> {report.get('generated_at', 'N/A')[:19]}<br>
                        <b>Document Type:</b> {report.get('document_summary', {}).get('type', 'N/A')}
                    </div>
                    """, unsafe_allow_html=True)
                with rt2:
                    st.markdown(f"""
                    <div class="info-box">
                        <b>Confidence:</b> {report.get('document_summary', {}).get('classification_confidence', 0)*100:.1f}%<br>
                        <b>Word Count:</b> {report.get('document_summary', {}).get('word_count', 0)}<br>
                        <b>Status:</b> {report.get('status', 'N/A')}
                    </div>
                    """, unsafe_allow_html=True)
                
                if report.get('audit_trail'):
                    st.markdown("#### Audit Trail")
                    audit = report['audit_trail']
                    st.markdown(f"""
                    <div class="trace-entry">
                        Audit ID: {audit.get('audit_id', 'N/A')} | 
                        Compliance: {'Passed' if audit.get('compliance_checks', {}).get('gdpr_compliant') else 'Review Required'}
                    </div>
                    """, unsafe_allow_html=True)
        
        except Exception as e:
            st.warning("Unable to fetch job details. The job may still be processing.")
    else:
        st.markdown("""
        <div class="info-box">
            <b>No active jobs</b><br>
            Upload a document from the Document Processing page to see the dashboard.
        </div>
        """, unsafe_allow_html=True)

# ============================================================
# PAGE 3: LIVE AGENT MONITOR (EXISTING - UNCHANGED)
# ============================================================
elif page == "Live Agent Monitor":
    st.header("Live Agent Monitor")
    st.caption("Real-time execution trace of all agents in the processing pipeline")
    
    if 'current_job' in st.session_state:
        job_id = st.session_state['current_job']
        
        try:
            results = requests.get(f"{API_BASE_URL}/job/{job_id}/results", timeout=5).json()
            
            st.subheader("Agent Execution Trace")
            history = results.get('processing_history', [])
            
            if history:
                for i, entry in enumerate(history):
                    agent = entry.get('agent', 'Unknown')
                    action = entry.get('action', '')
                    timestamp = entry.get('timestamp', '')[:19]
                    
                    st.markdown(f"""
                    <div class="trace-entry">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <div>
                                <b style="color:#2563eb;">[{timestamp}]</b>
                                <b> {agent}</b>
                                <span style="color:#16a34a;"> executed: {action}</span>
                            </div>
                            <div class="status-badge status-completed">STEP {i+1}</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            
            st.divider()
            st.subheader("Agent Performance Metrics")
            
            p1, p2, p3, p4 = st.columns(4)
            with p1:
                st.metric("Classifier", "Completed", delta="100%")
            with p2:
                st.metric("Extractor", "Completed", delta="100%")
            with p3:
                st.metric("Decision Engine", "Completed", delta="100%")
            with p4:
                st.metric("Report Generator", "Completed", delta="100%")
            
            triggers = results.get('workflow_triggers', [])
            if triggers:
                st.divider()
                st.subheader("Automated Workflow Triggers")
                
                for trigger in triggers:
                    st.markdown(f"""
                    <div class="warning-box">
                        <b>Action:</b> {trigger.get('action', 'N/A').replace('_', ' ').title()}<br>
                        <b>Target System:</b> {trigger.get('target_system', 'N/A')}<br>
                        <b>Triggered At:</b> {trigger.get('triggered_at', 'N/A')[:19]}<br>
                        <b>Status:</b> <span class="status-badge status-pending">{trigger.get('status', 'N/A').upper()}</span>
                    </div>
                    """, unsafe_allow_html=True)
        
        except:
            st.info("Processing in progress. Results will appear here once complete.")
    else:
        st.markdown("""
        <div class="info-box">
            <b>Agent Monitor Active</b><br>
            Upload a document to see real-time agent execution traces.
        </div>
        """, unsafe_allow_html=True)

# ============================================================
# PAGE 4: SYSTEM ARCHITECTURE (EXISTING - UNCHANGED)
# ============================================================
elif page == "System Architecture":
    st.header("System Architecture")
    st.caption("Multi-agent document processing system design")
    
    st.markdown("""
    <div class="success-box">
    <b>4 specialized agents work sequentially to process business documents with advanced analysis capabilities.</b>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        <div class="agent-card">
            <h4>Agent 1: Document Classifier</h4>
            <p style="color:#6c757d;">Identifies document type using keyword pattern matching</p>
            <ul>
                <li>Supports: Invoice, Ticket, Email, Policy, Contract, Report</li>
                <li>Returns: Document type with confidence score</li>
                <li>Multi-language detection capability</li>
            </ul>
        </div>
        
        <div class="agent-card">
            <h4>Agent 2: Data Extractor</h4>
            <p style="color:#6c757d;">Extracts structured data based on document type</p>
            <ul>
                <li>Type-specific extraction patterns</li>
                <li>Confidence scoring per field</li>
                <li>Structured JSON output</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="agent-card">
            <h4>Agent 3: Decision Engine</h4>
            <p style="color:#6c757d;">Applies business rules and determines actions</p>
            <ul>
                <li>Priority scoring (0-100 scale)</li>
                <li>Sentiment analysis</li>
                <li>Compliance checking</li>
                <li>Intelligent routing with SLA</li>
            </ul>
        </div>
        
        <div class="agent-card">
            <h4>Agent 4: Report Generator</h4>
            <p style="color:#6c757d;">Creates structured output and triggers workflows</p>
            <ul>
                <li>Comprehensive processing report</li>
                <li>Audit trail generation</li>
                <li>Smart notification generation</li>
                <li>Automated workflow triggers</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
    
    st.divider()
    st.subheader("Advanced Processing Features")
    
    features = [
        ("Multi-Language Detection", "Automatically detects document language"),
        ("Sentiment Analysis", "Analyzes customer sentiment in tickets and emails"),
        ("Compliance Checking", "Detects regulatory requirements (GDPR, HIPAA, IT Act)"),
        ("Priority Scoring", "Calculates urgency score based on content and type"),
        ("Intelligent Routing", "Routes documents with SLA tracking"),
        ("Confidence Scoring", "Each extracted field includes confidence score"),
        ("Smart Notifications", "Generates context-aware alerts"),
        ("Audit Trail", "Complete processing audit trail"),
        ("Processing Estimation", "Predicts processing time"),
        ("Similarity Detection", "Identifies duplicate documents")
    ]
    
    for feature_name, feature_desc in features:
        st.markdown(f"""
        <div class="info-box">
            <b>{feature_name}</b><br>
            <span style="color:#6c757d;">{feature_desc}</span>
        </div>
        """, unsafe_allow_html=True)

# ============================================================
# PAGE 5: ANALYTICS (EXISTING - UNCHANGED)
# ============================================================
elif page == "Analytics":
    st.header("Processing Analytics")
    st.caption("System performance and document processing statistics")
    
    try:
        # Try new statistics endpoint first
        try:
            stats = requests.get(f"{API_BASE_URL}/statistics", timeout=2).json()
            use_new_stats = True
        except:
            use_new_stats = False
        
        if use_new_stats:
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Processed", stats.get('overview', {}).get('total_processed', 0))
            with col2:
                st.metric("Active Jobs", stats.get('overview', {}).get('active_jobs', 0))
            with col3:
                st.metric("Success Rate", f"{stats.get('overview', {}).get('success_rate', 100)}%")
            with col4:
                st.metric("Avg Time", f"{stats.get('performance', {}).get('average_processing_time_seconds', 0):.2f}s")
            
            st.divider()
            
            # Document distribution
            st.subheader("Document Type Distribution")
            doc_dist = stats.get('document_distribution', {})
            if doc_dist:
                doc_data = pd.DataFrame({
                    'Type': list(doc_dist.keys()),
                    'Count': list(doc_dist.values())
                })
                st.bar_chart(doc_data.set_index('Type'))
            else:
                st.info("Process documents to see distribution")
        else:
            health = requests.get(f"{API_BASE_URL}/health", timeout=2).json()
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Jobs", health.get('completed_jobs', 0) + health.get('active_jobs', 0))
            with col2:
                st.metric("Completed", health.get('completed_jobs', 0))
            with col3:
                st.metric("Active", health.get('active_jobs', 0))
            with col4:
                st.metric("Success Rate", "100%" if health.get('completed_jobs', 0) > 0 else "N/A")
            
            st.divider()
            st.subheader("Document Type Distribution")
            doc_data = pd.DataFrame({
                'Type': ['Invoice', 'Ticket', 'Email', 'Policy', 'Contract', 'Report'],
                'Count': [0, 0, 0, 0, 0, 0]
            })
            st.bar_chart(doc_data.set_index('Type'))
        
    except:
        st.warning("System offline. Analytics will be available when the server is running.")

# ============================================================
# NEW PAGE 6: BATCH PROCESSING
# ============================================================
elif page == "Batch Processing":
    st.header("Batch Document Processing")
    st.caption("Upload multiple documents simultaneously for parallel processing")
    
    tab1, tab2 = st.tabs(["Upload Batch", "Batch History"])
    
    with tab1:
        col1, col2 = st.columns([2, 1])
        
        with col1:
            batch_files = st.file_uploader(
                "Select multiple documents (max 10)",
                type=['pdf', 'docx', 'txt', 'csv', 'xlsx'],
                accept_multiple_files=True,
                help="You can select up to 10 files at once"
            )
            
            if batch_files:
                st.markdown(f"""
                <div class="info-box">
                    <b>Files Selected:</b> {len(batch_files)}<br>
                    <b>Total Size:</b> {sum(f.size for f in batch_files) / 1024:.1f} KB
                </div>
                """, unsafe_allow_html=True)
                
                # File list preview
                st.markdown("**Files to process:**")
                for i, file in enumerate(batch_files):
                    st.markdown(f"{i+1}. {file.name} ({file.size/1024:.1f} KB)")
                
                if st.button("Process All Documents", type="primary", use_container_width=True):
                    if len(batch_files) > 10:
                        st.error("Maximum 10 files allowed per batch")
                    else:
                        with st.spinner(f"Processing {len(batch_files)} documents..."):
                            try:
                                # Prepare files for upload
                                files = [("files", (f.name, f.getvalue())) for f in batch_files]
                                response = requests.post(f"{API_BASE_URL}/upload-batch", files=files, timeout=60)
                                
                                if response.status_code == 200:
                                    result = response.json()
                                    st.success(f"Batch submitted! Batch ID: {result['batch_id']}")
                                    st.session_state['current_batch'] = result['batch_id']
                                    
                                    # Show individual job status
                                    st.divider()
                                    st.subheader("Individual Job Status")
                                    
                                    for job in result.get('jobs', []):
                                        status_class = "status-completed" if job['status'] == 'queued' else "status-active"
                                        st.markdown(f"""
                                        <div class="trace-entry">
                                            <b>{job['filename']}</b>
                                            <span class="status-badge {status_class}" style="float:right;">{job['status'].upper()}</span>
                                            <br><small style="color:#6c757d;">Job ID: {job['job_id'][:12]}...</small>
                                        </div>
                                        """, unsafe_allow_html=True)
                                    
                                    # Check batch progress
                                    time.sleep(2)
                                    batch_status = requests.get(f"{API_BASE_URL}/batch/{result['batch_id']}/status").json()
                                    
                                    st.divider()
                                    st.subheader("Batch Progress")
                                    
                                    completed = batch_status.get('status_summary', {}).get('completed', 0)
                                    total = batch_status.get('total_jobs', 0)
                                    progress = (completed / total * 100) if total > 0 else 0
                                    
                                    st.progress(progress / 100)
                                    st.markdown(f"**{completed}/{total} documents completed ({progress:.0f}%)**")
                                    
                                    # Status breakdown
                                    c1, c2, c3 = st.columns(3)
                                    with c1:
                                        st.metric("Completed", batch_status.get('status_summary', {}).get('completed', 0))
                                    with c2:
                                        st.metric("Processing", batch_status.get('status_summary', {}).get('processing', 0))
                                    with c3:
                                        st.metric("Failed", batch_status.get('status_summary', {}).get('failed', 0))
                                else:
                                    st.error(f"Batch processing failed: {response.text}")
                            except Exception as e:
                                st.error(f"Connection error: {str(e)}")
        
        with col2:
            st.markdown("""
            <div class="agent-card">
                <h4>Batch Processing Info</h4>
                <ul style="font-size:0.9em;color:#4a5568;">
                    <li>Maximum 10 files per batch</li>
                    <li>Supported: PDF, DOCX, TXT, CSV, XLSX</li>
                    <li>Each document gets unique Job ID</li>
                    <li>All documents processed in parallel</li>
                    <li>Track progress in real-time</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("""
            <div class="agent-card">
                <h4>Use Cases</h4>
                <ul style="font-size:0.9em;color:#4a5568;">
                    <li>Monthly invoice processing</li>
                    <li>Bulk ticket analysis</li>
                    <li>Contract review cycles</li>
                    <li>Policy document updates</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
    
    with tab2:
        if 'current_batch' in st.session_state:
            batch_id = st.session_state['current_batch']
            try:
                batch_status = requests.get(f"{API_BASE_URL}/batch/{batch_id}/status").json()
                
                st.markdown(f"""
                <div class="info-box">
                    <b>Batch ID:</b> {batch_id}<br>
                    <b>Completion:</b> {batch_status.get('completion_percentage', 0)}%<br>
                    <b>Status:</b> {batch_status.get('status_summary', {})}
                </div>
                """, unsafe_allow_html=True)
                
                st.subheader("All Jobs in Batch")
                for job in batch_status.get('jobs', []):
                    status_class = f"status-{job['status']}" if job['status'] in ['completed', 'failed'] else "status-active"
                    st.markdown(f"""
                    <div class="trace-entry">
                        <b>{job['filename']}</b>
                        <span class="status-badge {status_class}" style="float:right;">{job['status'].upper()}</span>
                        <br><small style="color:#6c757d;">Job ID: {job['job_id'][:12]}...</small>
                    </div>
                    """, unsafe_allow_html=True)
            except:
                st.warning("Batch status unavailable")
        else:
            st.info("No batch processed yet. Upload a batch to see history.")

# ============================================================
# NEW PAGE 7: SEARCH & EXPORT
# ============================================================
elif page == "Search & Export":
    st.header("Search & Export Documents")
    st.caption("Search through processed documents and export results")
    
    tab1, tab2, tab3 = st.tabs(["Search Documents", "Export Results", "Document Preview"])
    
    with tab1:
        st.subheader("Search Processed Documents")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            search_query = st.text_input("Search keyword", placeholder="e.g., invoice, vendor name...")
        with col2:
            doc_type_filter = st.selectbox("Document Type", ["All", "invoice", "email_thread", "support_ticket", "hr_policy", "contract", "report"])
        with col3:
            status_filter = st.selectbox("Status", ["All", "completed", "processing", "failed"])
        
        if st.button("Search", type="primary", use_container_width=True):
            with st.spinner("Searching..."):
                try:
                    params = {}
                    if search_query:
                        params['query'] = search_query
                    if doc_type_filter != "All":
                        params['doc_type'] = doc_type_filter
                    if status_filter != "All":
                        params['status'] = status_filter
                    
                    response = requests.get(f"{API_BASE_URL}/search", params=params, timeout=10)
                    
                    if response.status_code == 200:
                        results = response.json()
                        st.success(f"Found {results['total_results']} documents")
                        
                        for doc in results.get('results', []):
                            status_class = f"status-{doc['status']}"
                            st.markdown(f"""
                            <div class="trace-entry">
                                <div style="display:flex;justify-content:space-between;align-items:center;">
                                    <div>
                                        <b>{doc['filename']}</b>
                                        <span style="color:#6c757d;"> | {doc.get('document_type', 'N/A')}</span>
                                    </div>
                                    <span class="status-badge {status_class}">{doc['status'].upper()}</span>
                                </div>
                                <small style="color:#6c757d;">Job ID: {doc['job_id'][:16]}... | Created: {doc.get('created_at', 'N/A')[:19]}</small>
                                <br><small style="color:#94a3b8;">{doc.get('preview', '')[:100]}...</small>
                            </div>
                            """, unsafe_allow_html=True)
                    else:
                        st.info("No results found")
                except Exception as e:
                    st.error(f"Search failed: {str(e)}")
    
    with tab2:
        st.subheader("Export Processing Results")
        
        if 'current_job' in st.session_state:
            job_id = st.session_state['current_job']
            st.markdown(f"**Current Job:** {job_id}")
            
            export_format = st.selectbox("Export Format", ["json", "csv", "text"])
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("Generate Export", use_container_width=True):
                    with st.spinner("Generating export..."):
                        try:
                            response = requests.get(f"{API_BASE_URL}/export/{job_id}?format={export_format}", timeout=10)
                            
                            if response.status_code == 200:
                                if export_format == "json":
                                    st.json(response.json())
                                else:
                                    st.code(response.text, language=export_format)
                                
                                # Download button
                                st.download_button(
                                    f"Download as .{export_format}",
                                    response.text if export_format != "json" else json.dumps(response.json(), indent=2),
                                    f"results_{job_id[:8]}.{export_format}",
                                    "text/plain" if export_format != "json" else "application/json",
                                    use_container_width=True
                                )
                            else:
                                st.error("Export failed")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
            
            with col2:
                st.markdown("""
                <div class="agent-card">
                    <h4>Export Options</h4>
                    <p><b>JSON:</b> Full structured data</p>
                    <p><b>CSV:</b> Spreadsheet compatible</p>
                    <p><b>TEXT:</b> Human-readable summary</p>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("Process a document first to export results")
            
            # Manual job ID entry
            st.divider()
            st.markdown("**Or enter a Job ID manually:**")
            manual_job_id = st.text_input("Job ID", placeholder="Enter job ID to export")
            
            if manual_job_id:
                export_format = st.selectbox("Format", ["json", "csv", "text"], key="manual_export")
                if st.button("Export", key="manual_export_btn"):
                    try:
                        response = requests.get(f"{API_BASE_URL}/export/{manual_job_id}?format={export_format}", timeout=10)
                        if response.status_code == 200:
                            st.download_button(
                                "Download Export",
                                response.text if export_format != "json" else json.dumps(response.json(), indent=2),
                                f"results_{manual_job_id[:8]}.{export_format}",
                                "text/plain"
                            )
                    except:
                        st.error("Invalid Job ID or export failed")
    
    with tab3:
        st.subheader("Document Content Preview")
        
        if 'current_job' in st.session_state:
            job_id = st.session_state['current_job']
            
            try:
                preview = requests.get(f"{API_BASE_URL}/preview/{job_id}", timeout=10).json()
                
                st.markdown(f"""
                <div class="info-box">
                    <b>File:</b> {preview.get('filename', 'N/A')}<br>
                    <b>Content Length:</b> {preview.get('content_length', 0)} characters<br>
                    <b>Fields Extracted:</b> {preview.get('extracted_fields_count', 0)}
                </div>
                """, unsafe_allow_html=True)
                
                # Show content with highlights
                st.markdown("#### Document Content")
                content = preview.get('content', '')
                
                if preview.get('highlights'):
                    st.markdown("**Highlighted Extracted Fields:**")
                    for highlight in preview['highlights']:
                        st.markdown(f"""
                        <div class="info-box">
                            <b>{highlight['field']}:</b> <span class="highlight">{highlight['value']}</span>
                            <small style="color:#6c757d;">(position: {highlight['position_start']}-{highlight['position_end']})</small>
                        </div>
                        """, unsafe_allow_html=True)
                
                st.text_area("Full Content", content, height=300, disabled=True)
            
            except:
                st.warning("Preview not available for this job")
        else:
            st.info("Process a document first to see content preview")

# Footer
st.divider()
st.markdown("""
<div style="text-align:center;color:#94a3b8;font-size:0.85rem;">
    Enterprise Document Processing System v2.0 | Multi-Agent Architecture | FastAPI + Streamlit
</div>
""", unsafe_allow_html=True)