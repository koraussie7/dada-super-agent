import json
import sys
from datetime import datetime
from hermes_tools import cronjob, read_file, send_message, skill_view # skill_view 추가
from pathlib import Path # Path 추가

def diagnose_and_report_issue():
    # 1. 모든 활성 크론 작업 목록 조회
    all_jobs_response = cronjob(action="list")
    
    if not all_jobs_response or not all_jobs_response.get("results"):
        send_message(message="❌ API Issue Monitor: Failed to retrieve cron job list. Check cronjob tool access.", target="origin")
        return

    jobs_data_str = all_jobs_response["results"][0]
    jobs_list = json.loads(jobs_data_str).get("jobs", [])

    error_jobs = [job for job in jobs_list if job.get("last_status") == "error" and job.get("enabled", True)]

    if not error_jobs:
        # send_message(message=f"✅ API Issue Monitor: All active cron jobs are running smoothly. ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})", target="origin")
        return # 문제가 없으면 보고하지 않습니다.

    report_messages = ["--- ⚠️ **Cron Job Error Report** ⚠️ ---"]

    for job in error_jobs:
        job_id = job.get("job_id", "N/A")
        job_name = job.get("name", "Unknown Job")
        last_error = job.get("last_delivery_error", "No specific delivery error reported.")
        script_path = job.get("script", "No script specified.")
        prompt_preview = job.get("prompt_preview", "No prompt preview.")
        
        script_content = ""
        if script_path and script_path != "No script specified." and (script_path.endswith(".py") or script_path.endswith(".sh")):
            try:
                # Assuming script_path is relative to ~/.hermes/scripts/ or absolute
                full_script_path = Path("/root/.hermes/scripts") / script_path if not Path(script_path).is_absolute() else Path(script_path)
                script_file_content = read_file(path=str(full_script_path))
                if script_file_content and script_file_content.get("content"):
                    script_content = script_file_content["content"][:1000] # 처음 1000자만
            except Exception as e:
                script_content = f"Failed to read script content: {e}"

        # Gemini 진단 요청을 위한 프롬프트 구성 (에이전트에게 전달될 텍스트)
        gemini_diagnosis_prompt_base = (
            f"Diagnose the following cron job error. Provide a concise root cause analysis and suggested solutions:\n"
            f"Cron Job Name: {job_name}\n"
            f"Job ID: {job_id}\n"
            f"Last Status: ERROR\n"
            f"Last Delivery Error: {last_error}\n"
            f"Script Path: {script_path}\n"
            f"Prompt Preview: {prompt_preview}"
        )
        if script_content:
            gemini_diagnosis_prompt_base += f"\nRelevant Script Content (first 1000 chars):\n```\n{script_content}\n```\n"

        # 실제 Gemini 진단 대신, 임시로 에러를 요약하고 에이전트에게 진단을 요청하는 텍스트를 포함합니다.
        # 이 부분은 에이전트가 최종 응답을 생성할 때, gemini-api-diagnostics Skill을 호출하도록 유도하는 역할만 합니다.
        gemini_diagnosis_result = f"_**(AI 진단 필요: 에이전트가 Gemini Skill을 사용하여 이 오류를 분석하고 해결책을 제시할 예정입니다.)**_"

        report_messages.append(f"\n--- Job: **{job_name}** ({job_id}) ---")
        report_messages.append(f"**Last Status:** ERROR")
        report_messages.append(f"**Last Delivery Error:** {last_error if last_error else 'N/A'}")
        report_messages.append(f"**Script:** `{script_path}`")
        report_messages.append(f"**Prompt Preview:** `{prompt_preview if prompt_preview else 'N/A'}`")
        report_messages.append(gemini_diagnosis_result)
        report_messages.append("--- End of Job Report ---")

    final_report = "\n\n".join(report_messages)
    send_message(message=final_report, target="origin")

diagnose_and_report_issue()
