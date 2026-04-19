"""
Prompt Enhancement schemas for SynthAI Pro.

This module contains Pydantic v2 schemas for prompt enhancement,
optimization, and improvement features.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EnhancementGoal(str, Enum):
    """Goals for prompt enhancement."""
    CLARITY = "clarity"
    SPECIFICITY = "specificity"
    CREATIVITY = "creativity"
    CONCISENESS = "conciseness"
    STRUCTURE = "structure"
    EXAMPLES = "examples"
    CONTEXT = "context"
    SAFETY = "safety"
    ALL = "all"


class EnhancementTechnique(str, Enum):
    """Techniques for prompt enhancement."""
    CHAIN_OF_THOUGHT = "chain_of_thought"
    FEW_SHOT = "few_shot"
    ROLE_PROMPTING = "role_prompting"
    STEP_BY_STEP = "step_by_step"
    CONTEXT_ENRICHMENT = "context_enrichment"
    CONSTRAINT_ADDITION = "constraint_addition"
    OUTPUT_FORMATTING = "output_formatting"


class PromptAnalysis(BaseModel):
    """Schema for prompt analysis results."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "clarity_score": 0.75,
                "specificity_score": 0.60,
                "structure_score": 0.80,
                "safety_score": 0.95,
                "overall_score": 0.78,
                "issues": [
                    {
                        "type": "vague_instruction",
                        "description": "The instruction 'generate good content' is too vague",
                        "suggestion": "Be specific about what 'good' means"
                    }
                ],
                "strengths": [
                    "Clear output format specified",
                    "Appropriate context provided"
                ]
            }
        }
    )
    
    clarity_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Clarity score (0-1)",
        examples=[0.75]
    )
    specificity_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Specificity score (0-1)",
        examples=[0.60]
    )
    structure_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Structure score (0-1)",
        examples=[0.80]
    )
    safety_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Safety score (0-1)",
        examples=[0.95]
    )
    overall_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Overall quality score (0-1)",
        examples=[0.78]
    )
    issues: List[Dict[str, str]] = Field(
        default_factory=list,
        description="Identified issues with the prompt",
        examples=[[{
            "type": "vague_instruction",
            "description": "The instruction 'generate good content' is too vague",
            "suggestion": "Be specific about what 'good' means"
        }]]
    )
    strengths: List[str] = Field(
        default_factory=list,
        description="Strengths of the prompt",
        examples=[["Clear output format specified", "Appropriate context provided"]]
    )
    weaknesses: Optional[List[str]] = Field(
        default=None,
        description="Weaknesses of the prompt",
    )
    suggestions: Optional[List[str]] = Field(
        default=None,
        description="Improvement suggestions",
    )
    estimated_tokens: Optional[int] = Field(
        default=None,
        description="Estimated token count for the prompt",
    )
    complexity_level: Optional[str] = Field(
        default=None,
        description="Complexity level of the prompt (simple, moderate, complex)",
    )


class EnhancePromptRequest(BaseModel):
    """Schema for prompt enhancement requests."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "prompt": "Generate customer support responses",
                "goals": ["clarity", "specificity", "examples"],
                "techniques": ["few_shot", "role_prompting"],
                "context": {
                    "domain": "customer_support",
                    "tone": "professional"
                },
                "examples": [
                    {
                        "input": "How do I reset my password?",
                        "output": "To reset your password, please..."
                    }
                ],
                "constraints": {
                    "max_length": 500,
                    "style": "concise"
                },
                "output_format": "json",
                "model": "gpt-4",
                "include_analysis": True
            }
        }
    )
    
    prompt: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="Original prompt to enhance",
        examples=["Generate customer support responses"]
    )
    goals: Optional[List[EnhancementGoal]] = Field(
        default=None,
        description="Enhancement goals to focus on",
        examples=[["clarity", "specificity", "examples"]]
    )
    techniques: Optional[List[EnhancementTechnique]] = Field(
        default=None,
        description="Enhancement techniques to apply",
        examples=[["few_shot", "role_prompting"]]
    )
    context: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional context for enhancement",
        examples=[{"domain": "customer_support", "tone": "professional"}]
    )
    examples: Optional[List[Dict[str, str]]] = Field(
        default=None,
        description="Example inputs/outputs for few-shot prompting",
        examples=[[{"input": "How do I reset my password?", "output": "To reset your password, please..."}]]
    )
    constraints: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Constraints to apply to the enhanced prompt",
        examples=[{"max_length": 500, "style": "concise"}]
    )
    output_format: Optional[str] = Field(
        default=None,
        description="Desired output format specification",
        examples=["json", "markdown", "structured"]
    )
    model: str = Field(
        default="gpt-4",
        description="Model to use for enhancement",
        examples=["gpt-4"]
    )
    include_analysis: bool = Field(
        default=True,
        description="Whether to include prompt analysis",
        examples=[True]
    )
    preserve_intent: bool = Field(
        default=True,
        description="Whether to preserve the original intent",
        examples=[True]
    )


class EnhancementChange(BaseModel):
    """Schema for a single enhancement change."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "type": "added_context",
                "description": "Added domain context for customer support",
                "location": "beginning",
                "technique": "context_enrichment"
            }
        }
    )
    
    type: str = Field(
        ...,
        description="Type of change made",
        examples=["added_context", "added_examples", "improved_structure"]
    )
    description: str = Field(
        ...,
        description="Description of the change",
        examples=["Added domain context for customer support"]
    )
    location: Optional[str] = Field(
        default=None,
        description="Where in the prompt the change was made",
        examples=["beginning", "middle", "end"]
    )
    technique: Optional[EnhancementTechnique] = Field(
        default=None,
        description="Technique used for this change",
        examples=["context_enrichment"]
    )


class EnhancePromptResponse(BaseModel):
    """Schema for prompt enhancement response."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "original_prompt": "Generate customer support responses",
                "enhanced_prompt": "You are a professional customer support agent. Generate helpful, empathetic responses to customer inquiries.\n\nExamples:\nInput: How do I reset my password?\nOutput: To reset your password...",
                "analysis": {
                    "clarity_score": 0.75,
                    "specificity_score": 0.60,
                    "structure_score": 0.80,
                    "safety_score": 0.95,
                    "overall_score": 0.78,
                    "issues": [],
                    "strengths": []
                },
                "enhanced_analysis": {
                    "clarity_score": 0.95,
                    "specificity_score": 0.90,
                    "structure_score": 0.95,
                    "safety_score": 0.95,
                    "overall_score": 0.94,
                    "issues": [],
                    "strengths": []
                },
                "changes": [
                    {
                        "type": "added_role",
                        "description": "Added role definition for customer support agent",
                        "technique": "role_prompting"
                    }
                ],
                "techniques_applied": ["role_prompting", "few_shot"],
                "model_used": "gpt-4",
                "enhancement_time_ms": 2500,
                "created_at": "2024-01-15T10:30:00Z"
            }
        }
    )
    
    original_prompt: str = Field(
        ...,
        description="Original prompt before enhancement",
        examples=["Generate customer support responses"]
    )
    enhanced_prompt: str = Field(
        ...,
        description="Enhanced prompt",
        examples=["You are a professional customer support agent. Generate helpful, empathetic responses..."]
    )
    analysis: Optional[PromptAnalysis] = Field(
        default=None,
        description="Analysis of the original prompt"
    )
    enhanced_analysis: Optional[PromptAnalysis] = Field(
        default=None,
        description="Analysis of the enhanced prompt"
    )
    changes: List[EnhancementChange] = Field(
        default_factory=list,
        description="List of changes made during enhancement"
    )
    techniques_applied: List[EnhancementTechnique] = Field(
        default_factory=list,
        description="Techniques that were successfully applied",
        examples=[["role_prompting", "few_shot"]]
    )
    model_used: str = Field(
        ...,
        description="Model used for enhancement",
        examples=["gpt-4"]
    )
    enhancement_time_ms: float = Field(
        ...,
        ge=0.0,
        description="Time taken for enhancement in milliseconds",
        examples=[2500]
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp of the enhancement",
        examples=["2024-01-15T10:30:00Z"]
    )


class PromptTemplate(BaseModel):
    """Schema for saved prompt templates."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Customer Support Template",
                "description": "Template for generating customer support responses",
                "template": "You are a {role}. Help the customer with: {issue}",
                "variables": ["role", "issue"],
                "category": "customer_support",
                "tags": ["support", "customer-service"],
                "created_by": "550e8400-e29b-41d4-a716-446655440001",
                "created_at": "2024-01-15T10:30:00Z"
            }
        }
    )
    
    id: UUID = Field(
        ...,
        description="Template ID",
        examples=["550e8400-e29b-41d4-a716-446655440000"]
    )
    name: str = Field(
        ...,
        description="Template name",
        examples=["Customer Support Template"]
    )
    description: Optional[str] = Field(
        default=None,
        description="Template description",
        examples=["Template for generating customer support responses"]
    )
    template: str = Field(
        ...,
        description="The prompt template with variables",
        examples=["You are a {role}. Help the customer with: {issue}"]
    )
    variables: List[str] = Field(
        default_factory=list,
        description="Variable names in the template",
        examples=[["role", "issue"]]
    )
    category: Optional[str] = Field(
        default=None,
        description="Template category",
        examples=["customer_support"]
    )
    tags: Optional[List[str]] = Field(
        default=None,
        description="Template tags",
        examples=[["support", "customer-service"]]
    )
    created_by: UUID = Field(
        ...,
        description="ID of the creator",
        examples=["550e8400-e29b-41d4-a716-446655440001"]
    )
    created_at: datetime = Field(
        ...,
        description="Creation timestamp",
        examples=["2024-01-15T10:30:00Z"]
    )
    updated_at: Optional[datetime] = Field(
        default=None,
        description="Last update timestamp",
        examples=["2024-01-15T10:30:00Z"]
    )


class PromptComparisonRequest(BaseModel):
    """Schema for comparing multiple prompts."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "prompts": [
                    "Generate customer support responses",
                    "You are a support agent. Generate helpful responses to customers."
                ],
                "test_input": "How do I reset my password?",
                "evaluation_criteria": ["clarity", "specificity", "helpfulness"],
                "model": "gpt-4"
            }
        }
    )
    
    prompts: List[str] = Field(
        ...,
        min_length=2,
        max_length=5,
        description="Prompts to compare",
        examples=[[
            "Generate customer support responses",
            "You are a support agent. Generate helpful responses to customers."
        ]]
    )
    test_input: Optional[str] = Field(
        default=None,
        description="Test input to evaluate prompts with",
        examples=["How do I reset my password?"]
    )
    evaluation_criteria: Optional[List[str]] = Field(
        default=None,
        description="Criteria to evaluate on",
        examples=[["clarity", "specificity", "helpfulness"]]
    )
    model: str = Field(
        default="gpt-4",
        description="Model to use for comparison",
        examples=["gpt-4"]
    )


class PromptComparisonResult(BaseModel):
    """Schema for a single prompt comparison result."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "prompt_index": 0,
                "prompt": "Generate customer support responses",
                "analysis": {
                    "overall_score": 0.65,
                    "clarity_score": 0.70,
                    "specificity_score": 0.60
                },
                "sample_output": "To reset your password, please...",
                "rank": 2
            }
        }
    )
    
    prompt_index: int = Field(
        ...,
        ge=0,
        description="Index of the prompt",
        examples=[0]
    )
    prompt: str = Field(
        ...,
        description="The prompt that was evaluated",
        examples=["Generate customer support responses"]
    )
    analysis: PromptAnalysis = Field(
        ...,
        description="Analysis of this prompt"
    )
    sample_output: Optional[str] = Field(
        default=None,
        description="Sample output if test_input was provided",
        examples=["To reset your password, please..."]
    )
    rank: int = Field(
        ...,
        ge=1,
        description="Rank among compared prompts (1 is best)",
        examples=[2]
    )


class PromptComparisonResponse(BaseModel):
    """Schema for prompt comparison response."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "results": [],
                "best_prompt_index": 1,
                "comparison_time_ms": 5000,
                "created_at": "2024-01-15T10:30:00Z"
            }
        }
    )
    
    results: List[PromptComparisonResult] = Field(
        ...,
        description="Results for each compared prompt"
    )
    best_prompt_index: int = Field(
        ...,
        ge=0,
        description="Index of the best performing prompt",
        examples=[1]
    )
    comparison_time_ms: float = Field(
        ...,
        ge=0.0,
        description="Total comparison time in milliseconds",
        examples=[5000]
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp of the comparison",
        examples=["2024-01-15T10:30:00Z"]
    )


# ─── Classes used by the enhance API routes ───────────────────────────────────

class EnhancementSuggestion(BaseModel):
    """A single enhancement suggestion."""
    type: str = Field(..., description="Type of suggestion (clarity, detail, structure, etc.)")
    description: str = Field(..., description="Description of the suggested change")
    priority: str = Field(default="medium", description="Priority: high, medium, low")
    example: Optional[str] = Field(default=None, description="Example of the improvement")


class EnhancementHistoryItem(BaseModel):
    """A record of a past enhancement."""
    original_prompt: str
    enhanced_prompt: str
    enhancement_type: str
    quality_score: Optional[float] = None
    enhanced_at: datetime


class EnhanceRequest(BaseModel):
    """Simple enhancement request used by the /enhance endpoint."""
    original_prompt: str = Field(..., min_length=10, description="Original prompt to enhance")
    goal: Optional[str] = Field(default=None, description="Enhancement goal (data_generation, question_answering, etc.)")
    context: Optional[str] = Field(default=None, description="Additional context")
    enhancement_type: Optional[str] = Field(default="all", description="Enhancement type: clarity, detail, structure, all")


class EnhanceResponse(BaseModel):
    """Response from the /enhance endpoint."""
    original_prompt: str
    enhanced_prompt: str
    improvements: Optional[List[str]] = Field(default=None, description="List of improvements made")
    suggestions: Optional[List[EnhancementSuggestion]] = Field(default=None, description="Enhancement suggestions")
    quality_score: Optional[float] = Field(default=None, description="Quality score 0-1")
    enhancement_type: str = Field(default="all")
    enhanced_at: Optional[datetime] = None
