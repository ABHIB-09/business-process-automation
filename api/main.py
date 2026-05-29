from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any
import uuid
from datetime import datetime
import os

app = FastAPI(title="Business Process Automation API", description="Multi-Agent Document Processing System", version="1.0.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

jobs_store: Dict[str, Dict[str, Any]] = {}

@app.get("/")
async def root():
    return {"message": "Business Process Automation API", "version": "1.0.0", "endpoints": {"/upload": "Upload document", "/job/{job_id}/status": "Check job status", "/job/{job_id}/results": "Get job results", "/health": "Health check"}}

@app.post("/upload")
async def upload_document(file: UploadFile = File(...), background_tasks: BackgroundTasks = None):
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        ext = file.filename.split('.')[-1].lower()
        allowed = {'pdf', 'docx', 'txt', 'csv', 'xlsx'}
        if ext not in allowed:
            raise HTTPException(status_code=400, detail=f"File type .{ext} not supported")
        content = await file.read()
        text_content = await extract_text(content, ext)
        job_id = str(uuid.uuid4())
        jobs_store[job_id] = {"status": "uploaded", "filename": file.filename, "created_at": datetime.now().isoformat(), "content_preview": text_content[:200] + "..."}
        if background_tasks:
            background_tasks.add_task(process_document_async, job_id, text_content)
        return {"job_id": job_id, "status": "uploaded", "message": "Document uploaded successfully. Processing started.", "check_status": f"/job/{job_id}/status"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/job/{job_id}/status")
async def get_job_status(job_id: str):
    if job_id not in jobs_store:
        raise HTTPException(status_code=404, detail="Job not found")
    job = jobs_store[job_id]
    return {"job_id": job_id, "status": job.get("status", "unknown"), "current_stage": job.get("current_stage", "N/A"), "created_at": job.get("created_at"), "updated_at": job.get("updated_at"), "processing_time_seconds": job.get("processing_time", 0)}

@app.get("/job/{job_id}/results")
async def get_job_results(job_id: str):
    if job_id not in jobs_store:
        raise HTTPException(status_code=404, detail="Job not found")
    job = jobs_store[job_id]
    if job.get("status") != "completed":
        raise HTTPException(status_code=400, detail="Job processing not completed")
    return job.get("results", {})

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat(), "active_jobs": len([j for j in jobs_store.values() if j["status"] == "processing"]), "completed_jobs": len([j for j in jobs_store.values() if j["status"] == "completed"])}

async def extract_text(content: bytes, file_type: str) -> str:
    if file_type == 'txt':
        return content.decode('utf-8', errors='ignore')
    elif file_type == 'pdf':
        try:
            from io import BytesIO
            import pypdf
            pdf_file = BytesIO(content)
            reader = pypdf.PdfReader(pdf_file)
            return " ".join([page.extract_text() for page in reader.pages])
        except:
            return f"[PDF content - {len(content)} bytes]"
    elif file_type == 'docx':
        try:
            from io import BytesIO
            import docx
            doc = docx.Document(BytesIO(content))
            return " ".join([para.text for para in doc.paragraphs])
        except:
            return f"[DOCX content - {len(content)} bytes]"
    else:
        return content.decode('utf-8', errors='ignore')

async def process_document_async(job_id: str, content: str):
    from agents.orchestrator import orchestrator
    import time
    start_time = time.time()
    jobs_store[job_id]["status"] = "processing"
    jobs_store[job_id]["updated_at"] = datetime.now().isoformat()
    try:
        result = await orchestrator.process_document(job_id, content)
        jobs_store[job_id].update({"status": "completed", "current_stage": result.current_stage.value, "processing_time": time.time() - start_time, "updated_at": datetime.now().isoformat(), "results": {"document_type": result.document_type.value if result.document_type else None, "confidence": result.classification_confidence, "extracted_data": result.extracted_data, "recommended_actions": result.recommended_action, "report": result.generated_report, "workflow_triggers": result.workflow_triggers, "processing_history": result.processing_history}})
    except Exception as e:
        jobs_store[job_id].update({"status": "failed", "error": str(e), "processing_time": time.time() - start_time, "updated_at": datetime.now().isoformat()})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

# ============================================================
# NEW FEATURE 1: BATCH DOCUMENT PROCESSING
# ============================================================
@app.post("/upload-batch")
async def upload_batch_documents(files: list[UploadFile] = File(...)):
    """Upload multiple documents at once for batch processing"""
    try:
        if not files:
            raise HTTPException(status_code=400, detail="No files provided")
        
        if len(files) > 10:
            raise HTTPException(status_code=400, detail="Maximum 10 files per batch")
        
        batch_id = str(uuid.uuid4())
        batch_results = []
        
        for file in files:
            if not file.filename:
                continue
            
            ext = file.filename.split('.')[-1].lower()
            allowed = {'pdf', 'docx', 'txt', 'csv', 'xlsx'}
            if ext not in allowed:
                batch_results.append({"filename": file.filename, "status": "skipped", "reason": f"Unsupported format .{ext}"})
                continue
            
            content = await file.read()
            text_content = await extract_text(content, ext)
            job_id = str(uuid.uuid4())
            
            jobs_store[job_id] = {
                "status": "uploaded",
                "filename": file.filename,
                "batch_id": batch_id,
                "created_at": datetime.now().isoformat(),
                "content_preview": text_content[:200] + "..."
            }
            
            # Process immediately for batch
            import asyncio
            asyncio.create_task(process_document_async(job_id, text_content))
            
            batch_results.append({
                "filename": file.filename,
                "job_id": job_id,
                "status": "queued"
            })
        
        return {
            "batch_id": batch_id,
            "total_files": len(files),
            "processed": len(batch_results),
            "jobs": batch_results,
            "check_batch_status": f"/batch/{batch_id}/status"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/batch/{batch_id}/status")
async def get_batch_status(batch_id: str):
    """Get status of all jobs in a batch"""
    batch_jobs = {jid: job for jid, job in jobs_store.items() if job.get("batch_id") == batch_id}
    
    if not batch_jobs:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    status_counts = {"completed": 0, "processing": 0, "failed": 0, "uploaded": 0}
    for job in batch_jobs.values():
        status = job.get("status", "unknown")
        if status in status_counts:
            status_counts[status] += 1
    
    return {
        "batch_id": batch_id,
        "total_jobs": len(batch_jobs),
        "status_summary": status_counts,
        "completion_percentage": round((status_counts["completed"] / len(batch_jobs)) * 100, 1) if batch_jobs else 0,
        "jobs": [{"job_id": jid, "filename": job["filename"], "status": job["status"]} for jid, job in batch_jobs.items()]
    }


# ============================================================
# NEW FEATURE 2: DOCUMENT COMPARISON
# ============================================================
@app.post("/compare-documents")
async def compare_documents(file1: UploadFile = File(...), file2: UploadFile = File(...)):
    """Compare two documents and find differences"""
    try:
        content1 = await file1.read()
        content2 = await file2.read()
        
        ext1 = file1.filename.split('.')[-1].lower()
        ext2 = file2.filename.split('.')[-1].lower()
        
        text1 = await extract_text(content1, ext1)
        text2 = await extract_text(content2, ext2)
        
        # Process both documents
        from agents.orchestrator import orchestrator
        import asyncio
        
        job_id1 = str(uuid.uuid4())
        job_id2 = str(uuid.uuid4())
        
        result1 = await orchestrator.process_document(job_id1, text1)
        result2 = await orchestrator.process_document(job_id2, text2)
        
        # Compare extracted data
        comparison = {
            "document_1": {"filename": file1.filename, "type": result1.document_type.value if result1.document_type else None, "extracted": result1.extracted_data},
            "document_2": {"filename": file2.filename, "type": result2.document_type.value if result2.document_type else None, "extracted": result2.extracted_data},
            "differences": {},
            "similarity_score": 0
        }
        
        # Find differences in extracted fields
        all_keys = set(result1.extracted_data.keys()) | set(result2.extracted_data.keys())
        differences = {}
        same_count = 0
        diff_count = 0
        
        for key in all_keys:
            val1 = result1.extracted_data.get(key)
            val2 = result2.extracted_data.get(key)
            if val1 != val2:
                differences[key] = {"doc1_value": val1, "doc2_value": val2, "match": False}
                diff_count += 1
            else:
                same_count += 1
        
        total = same_count + diff_count
        similarity = (same_count / total * 100) if total > 0 else 0
        
        comparison["differences"] = differences
        comparison["similarity_score"] = round(similarity, 2)
        comparison["fields_compared"] = total
        comparison["fields_matching"] = same_count
        comparison["fields_different"] = diff_count
        
        return comparison
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================
# NEW FEATURE 3: DOCUMENT EXPORT
# ============================================================
@app.get("/export/{job_id}")
async def export_results(job_id: str, format: str = "json"):
    """Export processing results in different formats"""
    if job_id not in jobs_store:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs_store[job_id]
    if job.get("status") != "completed":
        raise HTTPException(status_code=400, detail="Job not completed yet")
    
    results = job.get("results", {})
    
    if format == "json":
        return results
    elif format == "csv":
        # Convert to CSV format
        import io
        import csv
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write headers
        writer.writerow(["Field", "Value"])
        
        # Write extracted data
        extracted = results.get("extracted_data", {})
        for key, value in extracted.items():
            writer.writerow([key, value])
        
        # Write actions
        actions = results.get("recommended_actions", {})
        writer.writerow([])
        writer.writerow(["--- Actions ---", ""])
        for action in actions.get("recommended_workflow", []):
            writer.writerow(["Action", action])
        
        from fastapi.responses import PlainTextResponse
        return PlainTextResponse(content=output.getvalue(), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=results_{job_id[:8]}.csv"})
    
    elif format == "text":
        # Plain text summary
        summary = f"""
        DOCUMENT PROCESSING REPORT
        ==========================
        Job ID: {job_id}
        Document Type: {results.get('document_type', 'N/A')}
        Confidence: {results.get('confidence', 0) * 100:.1f}%
        
        EXTRACTED DATA:
        {results.get('extracted_data', {})}
        
        RECOMMENDED ACTIONS:
        {results.get('recommended_actions', {}).get('recommended_workflow', [])}
        
        WORKFLOW TRIGGERS:
        {len(results.get('workflow_triggers', []))} actions triggered
        """
        from fastapi.responses import PlainTextResponse
        return PlainTextResponse(content=summary, headers={"Content-Disposition": f"attachment; filename=report_{job_id[:8]}.txt"})
    
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {format}. Use json, csv, or text")


# ============================================================
# NEW FEATURE 4: DOCUMENT SEARCH
# ============================================================
@app.get("/search")
async def search_documents(query: str = "", doc_type: str = "", status: str = ""):
    """Search through processed documents"""
    results = []
    
    for job_id, job in jobs_store.items():
        matches = True
        
        # Filter by document type
        if doc_type and job.get("results", {}).get("document_type") != doc_type:
            matches = False
        
        # Filter by status
        if status and job.get("status") != status:
            matches = False
        
        # Search in content
        if query:
            preview = job.get("content_preview", "").lower()
            filename = job.get("filename", "").lower()
            if query.lower() not in preview and query.lower() not in filename:
                matches = False
        
        if matches:
            results.append({
                "job_id": job_id,
                "filename": job.get("filename"),
                "status": job.get("status"),
                "document_type": job.get("results", {}).get("document_type"),
                "created_at": job.get("created_at"),
                "preview": job.get("content_preview", "")[:100]
            })
    
    return {
        "query": query,
        "filters": {"doc_type": doc_type, "status": status},
        "total_results": len(results),
        "results": results[:20]  # Limit to 20 results
    }


# ============================================================
# NEW FEATURE 5: PROCESSING STATISTICS
# ============================================================
@app.get("/statistics")
async def get_processing_statistics():
    """Get detailed processing statistics"""
    all_jobs = list(jobs_store.values())
    completed_jobs = [j for j in all_jobs if j.get("status") == "completed"]
    
    # Document type distribution
    doc_types = {}
    for job in completed_jobs:
        doc_type = job.get("results", {}).get("document_type", "unknown")
        doc_types[doc_type] = doc_types.get(doc_type, 0) + 1
    
    # Average processing time
    processing_times = [j.get("processing_time", 0) for j in completed_jobs]
    avg_time = sum(processing_times) / len(processing_times) if processing_times else 0
    
    # Confidence distribution
    confidences = [j.get("results", {}).get("confidence", 0) for j in completed_jobs]
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0
    
    # Success rate
    failed_jobs = len([j for j in all_jobs if j.get("status") == "failed"])
    total_completed = len(completed_jobs) + failed_jobs
    success_rate = (len(completed_jobs) / total_completed * 100) if total_completed > 0 else 100
    
    # Hourly processing rate (last hour)
    one_hour_ago = datetime.now().timestamp() - 3600
    recent_jobs = [j for j in completed_jobs if datetime.fromisoformat(j.get("created_at", "")).timestamp() > one_hour_ago]
    
    return {
        "overview": {
            "total_processed": len(completed_jobs),
            "active_jobs": len([j for j in all_jobs if j.get("status") == "processing"]),
            "failed_jobs": failed_jobs,
            "success_rate": round(success_rate, 1)
        },
        "performance": {
            "average_processing_time_seconds": round(avg_time, 2),
            "average_confidence_score": round(avg_confidence * 100, 1),
            "documents_per_hour": len(recent_jobs)
        },
        "document_distribution": doc_types,
        "system_uptime": "Operational"
    }


# ============================================================
# NEW FEATURE 6: WEBHOOK NOTIFICATIONS
# ============================================================
webhook_store: Dict[str, str] = {}  # job_id -> webhook_url

@app.post("/webhook/register/{job_id}")
async def register_webhook(job_id: str, webhook_url: str):
    """Register a webhook to be called when processing completes"""
    if job_id not in jobs_store:
        raise HTTPException(status_code=404, detail="Job not found")
    
    webhook_store[job_id] = webhook_url
    
    # If job already completed, trigger webhook immediately
    if jobs_store[job_id].get("status") == "completed":
        import httpx
        async with httpx.AsyncClient() as client:
            try:
                await client.post(webhook_url, json={
                    "job_id": job_id,
                    "status": "completed",
                    "results": jobs_store[job_id].get("results", {})
                })
            except:
                pass
    
    return {
        "job_id": job_id,
        "webhook_registered": True,
        "webhook_url": webhook_url,
        "message": "Webhook will be called when processing completes"
    }


# ============================================================
# NEW FEATURE 7: DOCUMENT PREVIEW WITH HIGHLIGHTS
# ============================================================
@app.get("/preview/{job_id}")
async def get_document_preview(job_id: str):
    """Get document content with extracted fields highlighted"""
    if job_id not in jobs_store:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs_store[job_id]
    content = job.get("content_preview", "").replace("...", "")
    results = job.get("results", {})
    extracted = results.get("extracted_data", {})
    
    # Find positions of extracted values in content
    highlights = []
    for field, value in extracted.items():
        if value and isinstance(value, str) and value in content:
            position = content.find(value)
            highlights.append({
                "field": field,
                "value": value,
                "position_start": position,
                "position_end": position + len(value)
            })
    
    return {
        "job_id": job_id,
        "filename": job.get("filename"),
        "content": content,
        "content_length": len(content),
        "extracted_fields_count": len(extracted),
        "highlights": highlights,
        "highlighted_fields": [h["field"] for h in highlights]
    }


# ============================================================
# NEW FEATURE 8: API KEY MANAGEMENT
# ============================================================
import secrets
import hashlib

api_keys_store: Dict[str, Dict[str, Any]] = {}

@app.post("/admin/generate-api-key")
async def generate_api_key(client_name: str = "default", permissions: str = "read"):
    """Generate API key for external access"""
    api_key = secrets.token_urlsafe(32)
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    
    api_keys_store[key_hash] = {
        "client_name": client_name,
        "permissions": permissions,
        "created_at": datetime.now().isoformat(),
        "last_used": None,
        "request_count": 0
    }
    
    return {
        "api_key": api_key,
        "client_name": client_name,
        "permissions": permissions,
        "message": "Store this key securely. It will not be shown again.",
        "usage": "Include in headers: Authorization: Bearer YOUR_API_KEY"
    }


@app.get("/admin/api-keys")
async def list_api_keys():
    """List all API keys (without showing the actual keys)"""
    keys_list = []
    for key_hash, info in api_keys_store.items():
        keys_list.append({
            "key_prefix": key_hash[:8] + "...",
            "client_name": info["client_name"],
            "permissions": info["permissions"],
            "created_at": info["created_at"],
            "last_used": info["last_used"],
            "request_count": info["request_count"]
        })
    
    return {
        "total_keys": len(keys_list),
        "keys": keys_list
    }


# ============================================================
# UPDATE: Enhanced process_document_async with webhook support
# ============================================================
async def process_document_async_enhanced(job_id: str, content: str):
    """Enhanced processing with webhook notification"""
    from agents.orchestrator import orchestrator
    import time
    import httpx
    
    start_time = time.time()
    jobs_store[job_id]["status"] = "processing"
    jobs_store[job_id]["updated_at"] = datetime.now().isoformat()
    
    try:
        # Use enhanced processing if available, otherwise fallback to basic
        if hasattr(orchestrator, 'enhanced_process_document'):
            result = await orchestrator.enhanced_process_document(job_id, content)
        else:
            result = await orchestrator.process_document(job_id, content)
        
        jobs_store[job_id].update({
            "status": "completed",
            "current_stage": result.current_stage.value,
            "processing_time": time.time() - start_time,
            "updated_at": datetime.now().isoformat(),
            "results": {
                "document_type": result.document_type.value if result.document_type else None,
                "confidence": result.classification_confidence,
                "extracted_data": result.extracted_data,
                "recommended_actions": result.recommended_action,
                "report": result.generated_report,
                "workflow_triggers": result.workflow_triggers,
                "processing_history": result.processing_history
            }
        })
        
        # Trigger webhook if registered
        if job_id in webhook_store:
            async with httpx.AsyncClient() as client:
                try:
                    await client.post(webhook_store[job_id], json={
                        "job_id": job_id,
                        "status": "completed",
                        "document_type": result.document_type.value if result.document_type else None,
                        "timestamp": datetime.now().isoformat()
                    }, timeout=10)
                except:
                    pass  # Webhook failure shouldn't affect processing
        
    except Exception as e:
        jobs_store[job_id].update({
            "status": "failed",
            "error": str(e),
            "processing_time": time.time() - start_time,
            "updated_at": datetime.now().isoformat()
        })
        
        # Trigger webhook for failure
        if job_id in webhook_store:
            async with httpx.AsyncClient() as client:
                try:
                    await client.post(webhook_store[job_id], json={
                        "job_id": job_id,
                        "status": "failed",
                        "error": str(e),
                        "timestamp": datetime.now().isoformat()
                    }, timeout=10)
                except:
                    pass