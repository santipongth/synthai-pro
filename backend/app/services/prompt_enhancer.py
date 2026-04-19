"""
Prompt Enhancer Service - Prompt Optimization and Enhancement
=============================================================

This service provides intelligent prompt enhancement and optimization
to improve LLM response quality.

Features:
    - Prompt analysis and improvement suggestions
    - Context-aware enhancement
    - Template-based prompt generation
    - Thai language prompt support
    - Chain-of-thought prompting

Example:
    >>> service = PromptEnhancerService()
    >>> enhanced = await service.enhance(
    ...     "Explain AI",
    ...     style="detailed"
    ... )
    >>> print(enhanced.prompt)
"""

import re
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum

from ..core.llm_client import OpenAIClient

logger = logging.getLogger(__name__)


class EnhancementStyle(str, Enum):
    """Styles for prompt enhancement."""
    DETAILED = "detailed"
    CONCISE = "concise"
    CREATIVE = "creative"
    TECHNICAL = "technical"
    STEP_BY_STEP = "step_by_step"
    FEW_SHOT = "few_shot"


class PromptType(str, Enum):
    """Types of prompts for targeted enhancement."""
    QUESTION = "question"
    INSTRUCTION = "instruction"
    CREATIVE = "creative"
    ANALYTICAL = "analytical"
    CONVERSATIONAL = "conversational"
    CODE = "code"


@dataclass
class EnhancementResult:
    """Result of prompt enhancement."""
    original_prompt: str
    enhanced_prompt: str
    style: EnhancementStyle
    improvements: List[str]
    estimated_quality_improvement: float
    tokens_added: int


@dataclass
class PromptAnalysis:
    """Analysis of a prompt's characteristics."""
    prompt_type: PromptType
    complexity: str  # 'low', 'medium', 'high'
    clarity_score: float  # 0.0 to 1.0
    issues: List[str]
    suggestions: List[str]


class PromptEnhancerService:
    """
    Service for enhancing and optimizing prompts.
    
    This service analyzes prompts and applies various enhancement
techniques to improve LLM response quality.
    
    Enhancement Techniques:
        - Context addition: Add relevant context
        - Instruction clarification: Make instructions explicit
        - Output formatting: Specify desired output format
        - Chain-of-thought: Enable step-by-step reasoning
        - Few-shot examples: Add example inputs/outputs
    
    Attributes:
        ENHANCEMENT_TEMPLATES: Templates for different enhancement styles
        QUALITY_PATTERNS: Patterns to detect prompt quality issues
    """
    
    # Enhancement templates for different styles
    ENHANCEMENT_TEMPLATES: Dict[EnhancementStyle, str] = {
        EnhancementStyle.DETAILED: """Please provide a comprehensive and detailed response to the following:

{prompt}

Your response should:
- Cover all relevant aspects thoroughly
- Include specific examples where applicable
- Explain concepts clearly with supporting details
- Be well-structured with clear sections""",
        
        EnhancementStyle.CONCISE: """Please provide a brief, focused response to:

{prompt}

Requirements:
- Be direct and to the point
- Focus only on the most important information
- Keep the response concise while remaining complete
- Avoid unnecessary elaboration""",
        
        EnhancementStyle.CREATIVE: """Use your creativity to respond to:

{prompt}

Guidelines:
- Think outside the box
- Provide original and innovative ideas
- Feel free to explore multiple perspectives
- Make the response engaging and inspiring""",
        
        EnhancementStyle.TECHNICAL: """Provide a technical response to:

{prompt}

Requirements:
- Use precise technical terminology
- Include technical details and specifications
- Reference relevant standards or best practices
- Structure information for technical audiences""",
        
        EnhancementStyle.STEP_BY_STEP: """Please solve this step-by-step:

{prompt}

Instructions:
1. Break down the problem into clear steps
2. Show your reasoning at each step
3. Explain why each step is necessary
4. Provide the final answer clearly""",
        
        EnhancementStyle.FEW_SHOT: """{examples}

Now, please respond to:

{prompt}

Follow the same format and style as the examples above."""
    }
    
    # Quality issue patterns
    QUALITY_PATTERNS: Dict[str, Dict[str, Any]] = {
        "vague": {
            "patterns": [r"\btell me about\b", r"\bexplain\b", r"\bdescribe\b"],
            "suggestion": "Be more specific about what aspects you want covered"
        },
        "no_context": {
            "patterns": [r"^\s*(what|how|why|when|where)\s", r"^\s*can you\s"],
            "suggestion": "Add context about your background knowledge or use case"
        },
        "no_format": {
            "patterns": [],
            "suggestion": "Specify the desired output format (e.g., bullet points, paragraphs)"
        },
        "too_broad": {
            "patterns": [r"\beverything\b", r"\ball\b", r"\bcomplete\b"],
            "suggestion": "Narrow down the scope to a specific aspect"
        }
    }
    
    # Few-shot examples for common tasks
    FEW_SHOT_EXAMPLES: Dict[str, List[Dict[str, str]]] = {
        "summarization": [
            {
                "input": "Summarize: The quick brown fox jumps over the lazy dog.",
                "output": "Summary: A fox jumps over a dog."
            },
            {
                "input": "Summarize: Artificial intelligence is transforming how we work and live.",
                "output": "Summary: AI is changing work and life."
            }
        ],
        "translation": [
            {
                "input": "Translate to Thai: Hello, how are you?",
                "output": "สวัสดี คุณสบายดีไหม"
            },
            {
                "input": "Translate to English: ขอบคุณมาก",
                "output": "Thank you very much"
            }
        ],
        "classification": [
            {
                "input": "Classify: 'This product is amazing!'",
                "output": "Sentiment: Positive"
            },
            {
                "input": "Classify: 'I am very disappointed.'",
                "output": "Sentiment: Negative"
            }
        ]
    }
    
    def __init__(self, openai_client: Optional[OpenAIClient] = None):
        """
        Initialize the Prompt Enhancer Service.
        
        Args:
            openai_client: Optional OpenAI client for AI-based enhancement
        """
        self.openai_client = openai_client
        logger.info("PromptEnhancerService initialized")
    
    async def enhance(
        self,
        prompt: str,
        style: EnhancementStyle = EnhancementStyle.DETAILED,
        context: Optional[str] = None,
        output_format: Optional[str] = None,
        examples: Optional[List[Dict[str, str]]] = None
    ) -> EnhancementResult:
        """
        Enhance a prompt with the specified style.
        
        Args:
            prompt: Original prompt to enhance
            style: Enhancement style to apply
            context: Optional context to add
            output_format: Desired output format specification
            examples: Optional few-shot examples
            
        Returns:
            EnhancementResult with enhanced prompt and metadata
            
        Example:
            >>> result = await service.enhance(
            ...     "Explain machine learning",
            ...     style=EnhancementStyle.STEP_BY_STEP
            ... )
            >>> print(result.enhanced_prompt)
        """
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty")
        
        logger.debug("Enhancing prompt with style=%s", style.value)
        
        original_length = len(prompt)
        improvements = []
        
        # Start with template
        if style == EnhancementStyle.FEW_SHOT and examples:
            enhanced = self._apply_few_shot_template(prompt, examples)
            improvements.append("Added few-shot examples for guidance")
        else:
            template = self.ENHANCEMENT_TEMPLATES.get(style)
            if template:
                enhanced = template.format(prompt=prompt)
                improvements.append(f"Applied {style.value} enhancement template")
            else:
                enhanced = prompt
        
        # Add context if provided
        if context:
            enhanced = self._add_context(enhanced, context)
            improvements.append("Added background context")
        
        # Add output format if specified
        if output_format:
            enhanced = self._add_output_format(enhanced, output_format)
            improvements.append(f"Specified output format: {output_format}")
        
        # Calculate improvements
        tokens_added = len(enhanced.split()) - len(prompt.split())
        quality_improvement = self._estimate_quality_improvement(
            prompt, enhanced, improvements
        )
        
        logger.info(
            "Prompt enhanced: +%d tokens, estimated %.0f%% quality improvement",
            tokens_added, quality_improvement * 100
        )
        
        return EnhancementResult(
            original_prompt=prompt,
            enhanced_prompt=enhanced,
            style=style,
            improvements=improvements,
            estimated_quality_improvement=quality_improvement,
            tokens_added=tokens_added
        )
    
    async def analyze(self, prompt: str) -> PromptAnalysis:
        """
        Analyze a prompt for quality and characteristics.
        
        Args:
            prompt: Prompt to analyze
            
        Returns:
            PromptAnalysis with detailed analysis
            
        Example:
            >>> analysis = await service.analyze("Tell me about AI")
            >>> print(analysis.prompt_type, analysis.complexity)
        """
        if not prompt:
            return PromptAnalysis(
                prompt_type=PromptType.CONVERSATIONAL,
                complexity="low",
                clarity_score=0.0,
                issues=["Empty prompt"],
                suggestions=["Provide a prompt to analyze"]
            )
        
        # Detect prompt type
        prompt_type = self._detect_prompt_type(prompt)
        
        # Assess complexity
        complexity = self._assess_complexity(prompt)
        
        # Check for issues
        issues = self._detect_issues(prompt)
        
        # Generate suggestions
        suggestions = self._generate_suggestions(prompt, issues)
        
        # Calculate clarity score
        clarity_score = self._calculate_clarity_score(prompt, issues)
        
        return PromptAnalysis(
            prompt_type=prompt_type,
            complexity=complexity,
            clarity_score=clarity_score,
            issues=issues,
            suggestions=suggestions
        )
    
    async def suggest_improvements(
        self,
        prompt: str,
        max_suggestions: int = 5
    ) -> List[str]:
        """
        Get improvement suggestions for a prompt.
        
        Args:
            prompt: Prompt to improve
            max_suggestions: Maximum number of suggestions
            
        Returns:
            List of improvement suggestions
        """
        analysis = await self.analyze(prompt)
        return analysis.suggestions[:max_suggestions]
    
    def _detect_prompt_type(self, prompt: str) -> PromptType:
        """Detect the type of prompt."""
        prompt_lower = prompt.lower()
        
        # Question patterns
        if any(prompt_lower.startswith(w) for w in ['what', 'how', 'why', 'when', 'where', 'who', 'which']):
            if 'code' in prompt_lower or 'function' in prompt_lower or 'program' in prompt_lower:
                return PromptType.CODE
            return PromptType.QUESTION
        
        # Instruction patterns
        if any(w in prompt_lower for w in ['write', 'create', 'generate', 'make', 'build']):
            if 'story' in prompt_lower or 'poem' in prompt_lower or 'creative' in prompt_lower:
                return PromptType.CREATIVE
            if 'code' in prompt_lower or 'script' in prompt_lower:
                return PromptType.CODE
            return PromptType.INSTRUCTION
        
        # Analytical patterns
        if any(w in prompt_lower for w in ['analyze', 'compare', 'evaluate', 'assess', 'review']):
            return PromptType.ANALYTICAL
        
        # Code patterns
        if any(w in prompt_lower for w in ['code', 'function', 'class', 'algorithm', 'debug']):
            return PromptType.CODE
        
        return PromptType.CONVERSATIONAL
    
    def _assess_complexity(self, prompt: str) -> str:
        """Assess the complexity of a prompt."""
        word_count = len(prompt.split())
        question_count = prompt.count('?')
        instruction_count = len([w for w in ['and', 'then', 'also', 'additionally'] if w in prompt.lower()])
        
        if word_count < 10 and question_count <= 1 and instruction_count == 0:
            return "low"
        elif word_count < 50 and question_count <= 3 and instruction_count <= 2:
            return "medium"
        else:
            return "high"
    
    def _detect_issues(self, prompt: str) -> List[str]:
        """Detect quality issues in a prompt."""
        issues = []
        prompt_lower = prompt.lower()
        
        for issue_type, config in self.QUALITY_PATTERNS.items():
            for pattern in config["patterns"]:
                if re.search(pattern, prompt_lower):
                    issues.append(config["suggestion"])
                    break
        
        # Check for very short prompts
        if len(prompt.split()) < 5:
            issues.append("Prompt is very short - consider adding more detail")
        
        # Check for ambiguity
        ambiguous_words = ['it', 'this', 'that', 'they', 'them']
        if any(f' {w} ' in f' {prompt_lower} ' for w in ambiguous_words):
            issues.append("Contains ambiguous references - be more specific")
        
        return issues
    
    def _generate_suggestions(self, prompt: str, issues: List[str]) -> List[str]:
        """Generate improvement suggestions."""
        suggestions = issues.copy()
        
        prompt_type = self._detect_prompt_type(prompt)
        
        # Type-specific suggestions
        if prompt_type == PromptType.QUESTION:
            suggestions.append("Consider specifying the depth of answer you want")
        elif prompt_type == PromptType.INSTRUCTION:
            suggestions.append("Specify any constraints or requirements")
        elif prompt_type == PromptType.CODE:
            suggestions.append("Mention the programming language and any libraries")
        elif prompt_type == PromptType.CREATIVE:
            suggestions.append("Specify tone, style, or target audience")
        elif prompt_type == PromptType.ANALYTICAL:
            suggestions.append("Define the criteria for analysis")
        
        # Add format suggestion if not present
        if not any('format' in s.lower() for s in suggestions):
            suggestions.append("Specify desired output format (bullet points, paragraphs, etc.)")
        
        return suggestions
    
    def _calculate_clarity_score(self, prompt: str, issues: List[str]) -> float:
        """Calculate a clarity score for the prompt."""
        base_score = 1.0
        
        # Deduct for issues
        base_score -= len(issues) * 0.15
        
        # Deduct for very short prompts
        word_count = len(prompt.split())
        if word_count < 5:
            base_score -= 0.2
        
        # Bonus for structure
        if any(c in prompt for c in ['.', ':', ';', '-', '\n']):
            base_score += 0.1
        
        return max(0.0, min(1.0, base_score))
    
    def _apply_few_shot_template(
        self,
        prompt: str,
        examples: List[Dict[str, str]]
    ) -> str:
        """Apply few-shot template with examples."""
        example_text = "Here are some examples:\n\n"
        
        for i, ex in enumerate(examples, 1):
            example_text += f"Example {i}:\n"
            example_text += f"Input: {ex['input']}\n"
            example_text += f"Output: {ex['output']}\n\n"
        
        template = self.ENHANCEMENT_TEMPLATES[EnhancementStyle.FEW_SHOT]
        return template.format(examples=example_text, prompt=prompt)
    
    def _add_context(self, prompt: str, context: str) -> str:
        """Add context to a prompt."""
        return f"Context: {context}\n\n{prompt}"
    
    def _add_output_format(self, prompt: str, format_spec: str) -> str:
        """Add output format specification to a prompt."""
        return f"{prompt}\n\nPlease format your response as: {format_spec}"
    
    def _estimate_quality_improvement(
        self,
        original: str,
        enhanced: str,
        improvements: List[str]
    ) -> float:
        """Estimate the quality improvement from enhancement."""
        # Base improvement from number of enhancements
        base_improvement = min(0.5, len(improvements) * 0.1)
        
        # Bonus for length increase (up to a point)
        length_ratio = len(enhanced) / max(len(original), 1)
        if 1.2 <= length_ratio <= 3.0:
            base_improvement += 0.1
        
        # Cap at reasonable maximum
        return min(0.8, base_improvement)
    
    def get_few_shot_examples(self, task_type: str) -> List[Dict[str, str]]:
        """
        Get few-shot examples for a task type.
        
        Args:
            task_type: Type of task (e.g., 'summarization', 'translation')
            
        Returns:
            List of example dictionaries
        """
        return self.FEW_SHOT_EXAMPLES.get(task_type, [])
    
    async def auto_enhance(
        self,
        prompt: str,
        llm_client: Optional[OpenAIClient] = None
    ) -> EnhancementResult:
        """
        Automatically enhance a prompt using AI.
        
        Uses an LLM to analyze and improve the prompt intelligently.
        
        Args:
            prompt: Original prompt
            llm_client: Optional LLM client to use
            
        Returns:
            EnhancementResult with AI-enhanced prompt
        """
        client = llm_client or self.openai_client
        
        if not client:
            # Fallback to rule-based enhancement
            return await self.enhance(prompt, style=EnhancementStyle.DETAILED)
        
        enhancement_prompt = f"""You are a prompt engineering expert. Improve the following prompt to get better results from an AI assistant.

Original Prompt:
{prompt}

Please provide:
1. An improved version of the prompt
2. A brief explanation of what you changed and why

Improved Prompt:"""
        
        try:
            response = await client.generate(
                prompt=enhancement_prompt,
                temperature=0.3,
                max_tokens=1024
            )
            
            enhanced_text = response.get("text", prompt).strip()
            
            # Extract just the improved prompt if there's explanation
            if "Improved Prompt:" in enhanced_text:
                enhanced_text = enhanced_text.split("Improved Prompt:")[-1].strip()
            
            return EnhancementResult(
                original_prompt=prompt,
                enhanced_prompt=enhanced_text,
                style=EnhancementStyle.DETAILED,
                improvements=["AI-powered enhancement applied"],
                estimated_quality_improvement=0.3,
                tokens_added=len(enhanced_text.split()) - len(prompt.split())
            )
            
        except Exception as e:
            logger.error("AI enhancement failed: %s", e)
            # Fallback to rule-based
            return await self.enhance(prompt, style=EnhancementStyle.DETAILED)
    
    def create_template(
        self,
        template_name: str,
        template_text: str,
        variables: List[str]
    ) -> Dict[str, Any]:
        """
        Create a reusable prompt template.
        
        Args:
            template_name: Name of the template
            template_text: Template text with {variable} placeholders
            variables: List of variable names
            
        Returns:
            Template dictionary
        """
        return {
            "name": template_name,
            "template": template_text,
            "variables": variables,
            "created_at": datetime.utcnow().isoformat()
        }
    
    def apply_template(
        self,
        template: Dict[str, Any],
        variable_values: Dict[str, str]
    ) -> str:
        """
        Apply a template with variable values.
        
        Args:
            template: Template dictionary
            variable_values: Values for template variables
            
        Returns:
            Filled template string
        """
        template_text = template["template"]
        
        # Validate all variables are provided
        missing = set(template["variables"]) - set(variable_values.keys())
        if missing:
            raise ValueError(f"Missing template variables: {missing}")
        
        return template_text.format(**variable_values)
