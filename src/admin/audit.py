"""
Auditing system for tracking actions and changes.
"""
from __future__ import annotations
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import json
from enum import Enum


class AuditLogType(str, Enum):
    """Types of audit log entries."""
    CAMPAIGN_GENERATION = "generation"
    TRAFFIC_SIMULATION = "simulation"
    CONFIG_CHANGE = "config"
    WINNER_DETERMINATION = "winner"
    KEYWORD_PROMOTION = "keyword"
    MANIFEST_UPDATE = "manifest"
    ADMIN_ACTION = "admin"
    HARNESS_WARNING = "harness_warning"  # Phase 3: Harness warnings


class AuditLogger:
    """Logger for audit events."""
    
    def __init__(self, log_dir: str = "data/audit"):
        """
        Initialize audit logger.
        
        Args:
            log_dir: Directory to store audit logs
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_dir / "audit.log"
    
    def log(
        self,
        log_type: AuditLogType,
        action: str,
        details: Optional[Dict[str, Any]] = None,
        user: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log an audit event.
        
        Args:
            log_type: Type of log entry
            action: Action description
            details: Additional details about the action
            user: User who performed the action (optional)
            metadata: Additional metadata
        """
        entry = {
            'timestamp': datetime.now().isoformat(),
            'type': log_type.value,
            'action': action,
            'user': user or 'system',
            'details': details or {},
            'metadata': metadata or {}
        }
        
        # Append to log file
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(entry) + '\n')
    
    def log_campaign_generation(
        self,
        campaign_count: int,
        output_dir: str,
        config_path: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log campaign generation event."""
        self.log(
            AuditLogType.CAMPAIGN_GENERATION,
            "Campaign generation completed",
            details={
                'campaign_count': campaign_count,
                'output_dir': output_dir,
                'config_path': config_path
            },
            metadata=metadata
        )
    
    def log_harness_warnings(
        self,
        campaign_id: str,
        variation_id: str,
        warning_count: int,
        warning_score: float,
        warnings_by_family: Dict[str, int],
        warnings_by_severity: Dict[str, int],
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log harness warnings for a campaign variation (Phase 3).
        
        Args:
            campaign_id: Campaign ID
            variation_id: Variation ID
            warning_count: Total number of warnings
            warning_score: Overall warning score (0-1, higher = worse)
            warnings_by_family: Warning counts by family
            warnings_by_severity: Warning counts by severity
            metadata: Additional metadata
        """
        self.log(
            AuditLogType.HARNESS_WARNING,
            f"Harness warnings for {campaign_id}/{variation_id}",
            details={
                'campaign_id': campaign_id,
                'variation_id': variation_id,
                'warning_count': warning_count,
                'warning_score': warning_score,
                'warnings_by_family': warnings_by_family,
                'warnings_by_severity': warnings_by_severity
            },
            metadata=metadata
        )
    
    def log_traffic_simulation(
        self,
        manifest_path: str,
        winners_count: int,
        total_variations: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log traffic simulation event."""
        self.log(
            AuditLogType.TRAFFIC_SIMULATION,
            "Traffic simulation completed",
            details={
                'manifest_path': manifest_path,
                'winners_count': winners_count,
                'total_variations': total_variations
            },
            metadata=metadata
        )
    
    def log_winner_determination(
        self,
        campaign_id: str,
        winner_variation_id: str,
        metrics: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log winner determination event."""
        self.log(
            AuditLogType.WINNER_DETERMINATION,
            f"Winner determined for campaign {campaign_id}",
            details={
                'campaign_id': campaign_id,
                'winner_variation_id': winner_variation_id,
                'metrics': metrics
            },
            metadata=metadata
        )
    
    def log_keyword_promotion(
        self,
        persona_id: str,
        keywords: List[str],
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log keyword promotion event."""
        self.log(
            AuditLogType.KEYWORD_PROMOTION,
            f"Keywords promoted for persona {persona_id}",
            details={
                'persona_id': persona_id,
                'keywords': keywords,
                'keyword_count': len(keywords)
            },
            metadata=metadata
        )
    
    def log_config_change(
        self,
        config_file: str,
        changes: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log configuration change event."""
        self.log(
            AuditLogType.CONFIG_CHANGE,
            f"Configuration changed: {config_file}",
            details={
                'config_file': config_file,
                'changes': changes
            },
            metadata=metadata
        )


# Global logger instance
_audit_logger: Optional[AuditLogger] = None


def get_audit_logger() -> AuditLogger:
    """Get global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger


def get_audit_logs(
    limit: int = 100,
    log_type: Optional[str] = None,
    log_dir: str = "data/audit"
) -> List[Dict[str, Any]]:
    """
    Get audit logs.
    
    Args:
        limit: Maximum number of logs to return
        log_type: Filter by log type (optional)
        log_dir: Directory containing audit logs
    
    Returns:
        List of audit log entries (most recent first)
    """
    log_file = Path(log_dir) / "audit.log"
    if not log_file.exists():
        return []
    
    logs = []
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    entry = json.loads(line)
                    if log_type is None or entry.get('type') == log_type:
                        logs.append(entry)
    except Exception:
        pass
    
    # Return most recent first, limited
    logs.reverse()
    return logs[:limit]
