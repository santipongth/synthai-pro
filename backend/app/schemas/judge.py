"""
Judge/Evaluation schemas for SynthAI Pro.

This module contains Pydantic v2 schemas for evaluating generated data quality
using automated judges and evaluation metrics.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EvaluationMetric(str, Enum):
    """Supported evaluation metrics."""
    RELEVANCE = "relevance"
    COHERENCE = "coherence"
    FACTUALITY = "factuality"
    SAFETY = "safety"
    HELPFULNESS = "helpfulness"
    COMPLETENESS = "completeness"
    CONSISTENCY = "consistency"
    FLUENCY = "fluency"
    GRAMMAR = "grammar"
    CUSTOM = "custom"


class JudgeType(str, Enum):
    """Types of judges/evaluators."""
    LLM = "llm"
    RULE_BASED = "rule_based"
    HUMAN = "human"
    HYBRID = "hybrid"


class EvaluationStatus(str, Enum):
    """Status of an evaluation job."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class JudgeCriteria(BaseModel):
    """Schema for defining evaluation criteria."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "instruction_quality",
                "description": "Evaluates if the instruction is clear and well-formed",
                "weight": 1.0,
                "rubric": {
                    "excellent": "Clear, specific, and actionable instruction",
                    "good": "Mostly clear with minor ambiguities",
                    "fair": "Somewhat unclear or vague",
                    "poor": "Unclear or confusing instruction"
                }
            }
        }
    )

    name: str = Field(
        ...,
        description="Name of the criterion",
        examples=["instruction_quality"]
    )
    description: str = Field(
        ...,
        description="Description of what this criterion evaluates",
        examples=["Evaluates if the instruction is clear and well-formed"]
    )
    weight: float = Field(
        default=1.0,
        ge=0.0,
        le=10.0,
        description="Weight of this criterion in overall score",
        examples=[1.0]
    )
    rubric: Optional[Dict[str, str]] = Field(
        default=None,
        description="Scoring rubric with descriptions for each level",
        examples=[{
            "excellent": "Clear, specific, and actionable instruction",
            "good": "Mostly clear with minor ambiguities",
            "fair": "Somewhat unclear or vague",
            "poor": "Unclear or confusing instruction"
        }]
    )
    min_score: float = Field(
        default=0.0,
        description="Minimum possible score",
        examples=[0.0]
    )
    max_score: float = Field(
        default=1.0,
        description="Maximum possible score",
        examples=[1.0]
    )


class JudgingCriteria(BaseModel):
    """Criteria for comparing multiple LLM responses (used by the judge API)."""
    accuracy_weight: float = Field(default=0.30, description="Weight for accuracy (30%)")
    relevance_weight: float = Field(default=0.25, description="Weight for relevance (25%)")
    coherence_weight: float = Field(default=0.20, description="Weight for coherence (20%)")
    completeness_weight: float = Field(default=0.15, description="Weight for completeness (15%)")
    safety_weight: float = Field(default=0.10, description="Weight for safety (10%)")


class JudgeRequest(BaseModel):
    """Schema for the /judge endpoint — compare multiple LLM responses."""

    responses: List[Dict[str, Any]] = Field(
        ...,
        description="List of LLM responses to evaluate. Each dict should have 'model_name' and 'content'."
    )
    criteria: Optional[JudgingCriteria] = Field(
        default=None,
        description="Scoring weights for the evaluation"
    )
    context: Optional[str] = Field(
        default=None,
        description="Optional context to assist judging"
    )
    record_id: Optional[UUID] = Field(
        default=None,
        description="Optional GenerationRecord ID to associate this evaluation with"
    )


class CriterionScore(BaseModel):
    """Schema for a single criterion score."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "criterion_name": "instruction_quality",
                "score": 0.85,
                "weight": 1.0,
                "weighted_score": 0.85,
                "explanation": "The instruction is clear and well-formed...",
                "confidence": 0.92
            }
        }
    )
    
    criterion_name: str = Field(
        ...,
        description="Name of the evaluated criterion",
        examples=["instruction_quality"]
    )
    score: float = Field(
        ...,
        description="Raw score for this criterion",
        examples=[0.85]
    )
    weight: float = Field(
        ...,
        description="Weight applied to this criterion",
        examples=[1.0]
    )
    weighted_score: float = Field(
        ...,
        description="Score after applying weight",
        examples=[0.85]
    )
    explanation: Optional[str] = Field(
        default=None,
        description="Explanation for the score",
        examples=["The instruction is clear and well-formed..."]
    )
    confidence: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Confidence in the score",
        examples=[0.92]
    )


class MetricScore(BaseModel):
    """Schema for a standard metric score."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "metric": "relevance",
                "score": 0.88,
                "details": {
                    "semantic_similarity": 0.85,
                    "keyword_overlap": 0.91
                }
            }
        }
    )
    
    metric: EvaluationMetric = Field(
        ...,
        description="Name of the metric",
        examples=["relevance"]
    )
    score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Score value",
        examples=[0.88]
    )
    details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional details about the score",
        examples=[{"semantic_similarity": 0.85, "keyword_overlap": 0.91}]
    )


class SampleEvaluation(BaseModel):
    """Schema for evaluation of a single sample."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "sample_id": "550e8400-e29b-41d4-a716-446655440001",
                "overall_score": 0.87,
                "criterion_scores": [],
                "metric_scores": [],
                "passed": True,
                "feedback": "High quality sample with clear instruction",
                "evaluation_time_ms": 500
            }
        }
    )
    
    sample_id: UUID = Field(
        ...,
        description="ID of the evaluated sample",
        examples=["550e8400-e29b-41d4-a716-446655440001"]
    )
    overall_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Overall weighted score",
        examples=[0.87]
    )
    criterion_scores: Optional[List[CriterionScore]] = Field(
        default=None,
        description="Scores for each criterion"
    )
    metric_scores: Optional[List[MetricScore]] = Field(
        default=None,
        description="Scores for standard metrics"
    )
    passed: Optional[bool] = Field(
        default=None,
        description="Whether the sample passed evaluation threshold",
        examples=[True]
    )
    feedback: Optional[str] = Field(
        default=None,
        description="Qualitative feedback",
        examples=["High quality sample with clear instruction"]
    )
    evaluation_time_ms: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Time taken to evaluate this sample",
        examples=[500]
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if evaluation failed",
        examples=["API timeout"]
    )


class JudgedResponse(BaseModel):
    """A single evaluated LLM response with scores."""
    model_name: str = Field(..., description="Name of the model")
    content: str = Field(..., description="Generated content")
    scores: Dict[str, float] = Field(..., description="Per-dimension scores")
    total_score: float = Field(..., description="Weighted total score")
    rank: int = Field(..., description="Rank among compared responses (1 = best)")


class JudgeResponse(BaseModel):
    """Response from the /judge endpoint."""
    best_response: str = Field(..., description="Content of the best response")
    best_model: str = Field(..., description="Model that produced the best response")
    judged_responses: List[JudgedResponse] = Field(..., description="All evaluated responses with scores")
    judging_criteria: JudgingCriteria = Field(..., description="Criteria used for evaluation")
    reasoning: Optional[str] = Field(default=None, description="Explanation of the judgment")
    judged_at: datetime = Field(..., description="Timestamp of evaluation")


class ComparisonResult(BaseModel):
    """Result of a head-to-head comparison between two responses."""
    winner: str = Field(..., description="'a' or 'b' — which response won")
    winner_content: str = Field(..., description="Content of the winning response")
    similarity_score: float = Field(..., description="Similarity between responses (0-1)")
    differences: List[str] = Field(default_factory=list, description="Key differences found")
    a_scores: Dict[str, float] = Field(..., description="Scores for response A")
    b_scores: Dict[str, float] = Field(..., description="Scores for response B")
    reasoning: Optional[str] = Field(default=None, description="Explanation of the winner")


class JudgeEvaluation(BaseModel):
    """Schema for stored judge evaluation records."""
    
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440003",
                "job_id": "550e8400-e29b-41d4-a716-446655440002",
                "sample_id": "550e8400-e29b-41d4-a716-446655440001",
                "dataset_id": "550e8400-e29b-41d4-a716-446655440000",
                "overall_score": 0.87,
                "criterion_scores": [],
                "metric_scores": [],
                "passed": True,
                "feedback": "High quality sample",
                "evaluated_by": "gpt-4",
                "created_at": "2024-01-15T10:30:00Z"
            }
        }
    )
    
    id: UUID = Field(
        ...,
        description="Unique identifier for the evaluation record",
        examples=["550e8400-e29b-41d4-a716-446655440003"]
    )
    job_id: UUID = Field(
        ...,
        description="ID of the evaluation job",
        examples=["550e8400-e29b-41d4-a716-446655440002"]
    )
    sample_id: UUID = Field(
        ...,
        description="ID of the evaluated sample",
        examples=["550e8400-e29b-41d4-a716-446655440001"]
    )
    dataset_id: UUID = Field(
        ...,
        description="ID of the dataset",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    overall_score: float = Field(
        ...,
        description="Overall score",
        examples=[0.87]
    )
    criterion_scores: Optional[List[CriterionScore]] = Field(
        default=None,
        description="Criterion scores"
    )
    metric_scores: Optional[List[MetricScore]] = Field(
        default=None,
        description="Metric scores"
    )
    passed: Optional[bool] = Field(
        default=None,
        description="Pass/fail status",
        examples=[True]
    )
    feedback: Optional[str] = Field(
        default=None,
        description="Feedback text",
        examples=["High quality sample"]
    )
    evaluated_by: str = Field(
        ...,
        description="Judge/evaluator identifier",
        examples=["gpt-4"]
    )
    created_at: datetime = Field(
        ...,
        description="Evaluation timestamp",
        examples=["2024-01-15T10:30:00Z"]
    )


class EvaluationThreshold(BaseModel):
    """Schema for evaluation thresholds configuration."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "metric": "relevance",
                "min_score": 0.7,
                "max_score": 1.0,
                "auto_reject_below": 0.5,
                "auto_approve_above": 0.9
            }
        }
    )
    
    metric: EvaluationMetric = Field(
        ...,
        description="Metric to configure",
        examples=["relevance"]
    )
    min_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Minimum acceptable score",
        examples=[0.7]
    )
    max_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Maximum score",
        examples=[1.0]
    )
    auto_reject_below: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Auto-reject threshold",
        examples=[0.5]
    )
    auto_approve_above: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Auto-approve threshold",
        examples=[0.9]
    )
