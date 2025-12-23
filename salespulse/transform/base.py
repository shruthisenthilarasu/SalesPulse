"""
Base classes for data transformation.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from salespulse.models import Order


@dataclass
class DataQualityIssue:
    """Represents a data quality issue found during transformation."""
    issue_type: str
    severity: str  # 'error', 'warning', 'info'
    message: str
    order_id: Optional[str] = None
    field_name: Optional[str] = None
    original_value: Optional[Any] = None
    corrected_value: Optional[Any] = None
    timestamp: datetime = field(default_factory=datetime.now)


class TransformationError(Exception):
    """Base exception for transformation errors."""
    pass


class Transformer(ABC):
    """Abstract base class for data transformers."""
    
    def __init__(self, name: str):
        """
        Initialize a transformer.
        
        Args:
            name: Name identifier for this transformer
        """
        self.name = name
        self.quality_issues: List[DataQualityIssue] = []
        self.stats = {
            "processed": 0,
            "transformed": 0,
            "errors": 0,
            "warnings": 0
        }
    
    @abstractmethod
    def transform(self, order: Order) -> Optional[Order]:
        """
        Transform a single Order object.
        
        Args:
            order: Order to transform
            
        Returns:
            Transformed Order or None if order should be filtered out
        """
        pass
    
    def record_issue(
        self,
        issue_type: str,
        severity: str,
        message: str,
        order_id: Optional[str] = None,
        field_name: Optional[str] = None,
        original_value: Optional[Any] = None,
        corrected_value: Optional[Any] = None
    ):
        """
        Record a data quality issue.
        
        Args:
            issue_type: Type of issue (e.g., 'missing_field', 'invalid_format')
            severity: 'error', 'warning', or 'info'
            message: Human-readable description
            order_id: ID of the order with the issue
            field_name: Name of the field with the issue
            original_value: Original value that caused the issue
            corrected_value: Corrected value (if applicable)
        """
        issue = DataQualityIssue(
            issue_type=issue_type,
            severity=severity,
            message=message,
            order_id=order_id,
            field_name=field_name,
            original_value=original_value,
            corrected_value=corrected_value
        )
        self.quality_issues.append(issue)
        
        if severity == "error":
            self.stats["errors"] += 1
        elif severity == "warning":
            self.stats["warnings"] += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """Get transformation statistics."""
        return {
            **self.stats,
            "transformer": self.name,
            "quality_issues_count": len(self.quality_issues)
        }
    
    def get_quality_report(self) -> Dict[str, Any]:
        """Get a summary of data quality issues."""
        issues_by_type = {}
        issues_by_severity = {"error": 0, "warning": 0, "info": 0}
        
        for issue in self.quality_issues:
            issues_by_type[issue.issue_type] = issues_by_type.get(issue.issue_type, 0) + 1
            issues_by_severity[issue.severity] += 1
        
        return {
            "total_issues": len(self.quality_issues),
            "by_type": issues_by_type,
            "by_severity": issues_by_severity,
            "issues": self.quality_issues
        }


