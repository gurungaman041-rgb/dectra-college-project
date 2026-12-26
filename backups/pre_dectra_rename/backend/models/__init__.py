"""VARSA Shield AI — Models Package"""
from backend.models.user import User
from backend.models.detection import Detection, DetectionMatch
from backend.models.analysis import AnalysisJob
from backend.models.reference import ReferenceContent
from backend.models.evidence import EvidenceRecord
from backend.models.report import Report
from backend.models.notification import Notification
from backend.models.audit import AuditLog, ManualReview
from backend.models.malware import MalwareScan, MalwareHashEntry
from backend.models.assistant import AssistantConfig, AssistantConversation, AssistantMessage
