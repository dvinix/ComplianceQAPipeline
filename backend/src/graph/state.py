import operator
from typing import Annotated, List, Dict, Optional, Any, TypedDict


#define the schema for a single compliance result
#this defines the state that gets passed around in the agentic workflow

class ComplianceIssue(TypedDict):
    category: str
    description: str #specific detail of violation
    severity: str  #CRITICAL | WARNING
    timestamp: Optional[str]


#define the global graph states
# this defines the state that gets passed around in the agentic workflow
class VideoAuditState(TypedDict):

    '''
    Defines the data schema for langgraph execution content
    Main Container: holds all the information about the audit 
    right from the initial URL to final report
    '''


    video_url : str
    video_id: str

    #ingestion and extraction data
    local_file_path: Optional[str]
    video_metadata: Dict[str, Any]
    transcript: Optional[str]
    ocr_text: List[str]


    #analysis output
    #stores the list of all the violation found by AI
    compliance_results: Annotated[List[ComplianceIssue],operator.add]

    final_status: str # Pass | Fail
    final_report: str # markdown

    #system observability
    #errors : API timeout, system level errors
    #list of system level crashes
    errors: Annotated[List[str], operator.add]