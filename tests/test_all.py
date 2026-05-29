"""
Test suite for Business Process Automation
"""
import pytest
from agents.orchestrator import AgentOrchestrator, ProcessingState, DocumentType, ProcessingStage

@pytest.fixture
def orchestrator():
    return AgentOrchestrator()

@pytest.mark.asyncio
async def test_classifier_invoice(orchestrator):
    """Test that classifier correctly identifies invoice documents"""
    content = "INVOICE #12345\nDate: 2024-01-15\nTotal Amount: $1,500.00\nVendor: ABC Corp"
    state = await orchestrator._run_classifier(
        ProcessingState(job_id="test-1", document_content=content)
    )
    assert state.document_type == DocumentType.INVOICE
    assert state.classification_confidence > 0.5

@pytest.mark.asyncio
async def test_extractor_invoice(orchestrator):
    """Test invoice data extraction"""
    content = "Invoice #INV-2024-001\nDate: 15/01/2024\nTotal: $1,500.00\nFrom: ABC Supplies"
    state = ProcessingState(
        job_id="test-2",
        document_content=content,
        document_type=DocumentType.INVOICE
    )
    result = await orchestrator._run_extractor(state)
    assert "invoice_number" in result.extracted_data
    assert result.extracted_data["invoice_number"] is not None

@pytest.mark.asyncio
async def test_full_pipeline(orchestrator):
    """Test complete processing pipeline"""
    content = """
    SUPPORT TICKET #TKT-2024-001
    Priority: HIGH
    Status: OPEN
    Category: Technical Issue
    Assigned To: John Doe
    
    Issue: Unable to access email system after password reset.
    User reports trying multiple times with new credentials.
    """
    
    result = await orchestrator.process_document("test-3", content)
    assert result.current_stage == ProcessingStage.COMPLETED
    assert result.document_type == DocumentType.SUPPORT_TICKET
    assert len(result.processing_history) == 4  # All 4 agents ran

def test_state_tracking():
    """Test processing state management"""
    state = ProcessingState(job_id="test-4", document_content="test")
    state.add_to_history("TestAgent", "test_action", {"key": "value"})
    
    assert len(state.processing_history) == 1
    assert state.processing_history[0]["agent"] == "TestAgent"
    assert state.processing_history[0]["details"]["key"] == "value"