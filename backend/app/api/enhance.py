"""
Prompt Enhancement API Routes

This module handles prompt enhancement functionality using AI
to improve and optimize user prompts for better generation results.
"""

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.enhance import (
    EnhanceRequest,
    EnhanceResponse,
    EnhancementSuggestion,
    EnhancementHistoryItem,
    PromptAnalysis
)
from app.schemas.common import ResponseBase
from app.services.prompt_enhancer import PromptEnhancerService

router = APIRouter()


@router.post("", response_model=ResponseBase[EnhanceResponse])
async def enhance_prompt(
    request: EnhanceRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    ปรับปรุงและเพิ่มประสิทธิภาพ Prompt (Enhance prompt)
    
    - วิเคราะห์ prompt ที่ให้มา
    - แนะนำวิธีการปรับปรุง
    - สร้าง prompt ที่ปรับปรุงแล้ว
    
    - **original_prompt**: Prompt ต้นฉบับ
    - **goal**: เป้าหมายของ prompt (เช่น data_generation, question_answering)
    - **context**: บริบทเพิ่มเติม
    - **enhancement_type**: ประเภทการปรับปรุง (clarity, detail, structure, all)
    
    Returns:
        - Prompt ที่ปรับปรุงแล้ว
        - คำแนะนำการปรับปรุง
        - คะแนนคุณภาพ
    """
    if not request.original_prompt or len(request.original_prompt.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Prompt ต้องมีความยาวอย่างน้อย 10 ตัวอักษร"
        )
    
    try:
        enhancer = PromptEnhancerService()
        
        enhancement_result = await enhancer.enhance(
            prompt=request.original_prompt,
            goal=request.goal,
            context=request.context,
            enhancement_type=request.enhancement_type or "all"
        )
        
        suggestions = [
            EnhancementSuggestion(
                type=s["type"],
                description=s["description"],
                priority=s.get("priority", "medium"),
                example=s.get("example")
            )
            for s in enhancement_result["suggestions"]
        ]
        
        return ResponseBase(
            success=True,
            message="ปรับปรุง prompt สำเร็จ",
            data=EnhanceResponse(
                original_prompt=request.original_prompt,
                enhanced_prompt=enhancement_result["enhanced_prompt"],
                improvements=enhancement_result["improvements"],
                suggestions=suggestions,
                quality_score=enhancement_result["quality_score"],
                enhancement_type=request.enhancement_type or "all",
                enhanced_at=enhancement_result["enhanced_at"]
            )
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"เกิดข้อผิดพลาดในการปรับปรุง prompt: {str(e)}"
        )


@router.post("/analyze", response_model=ResponseBase[PromptAnalysis])
async def analyze_prompt(
    prompt: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    วิเคราะห์คุณภาพของ Prompt (Analyze prompt quality)
    
    - วิเคราะห์จุดแข็งและจุดอ่อน
    - ให้คะแนนคุณภาพ
    - แนะนำการปรับปรุง
    
    - **prompt**: Prompt ที่ต้องการวิเคราะห์
    
    Returns:
        - คะแนนคุณภาพรวม
        - รายการจุดแข็ง
        - รายการจุดอ่อน
        - คำแนะนำ
    """
    if not prompt or len(prompt.strip()) < 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Prompt ต้องมีความยาวอย่างน้อย 5 ตัวอักษร"
        )
    
    try:
        enhancer = PromptEnhancerService()
        
        analysis = await enhancer.analyze(prompt)
        
        return ResponseBase(
            success=True,
            message="วิเคราะห์ prompt สำเร็จ",
            data=PromptAnalysis(
                overall_score=analysis["overall_score"],
                clarity_score=analysis["clarity_score"],
                specificity_score=analysis["specificity_score"],
                structure_score=analysis["structure_score"],
                strengths=analysis["strengths"],
                weaknesses=analysis["weaknesses"],
                suggestions=analysis["suggestions"],
                estimated_tokens=analysis.get("estimated_tokens"),
                complexity_level=analysis.get("complexity_level")
            )
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"เกิดข้อผิดพลาดในการวิเคราะห์: {str(e)}"
        )


@router.post("/batch", response_model=ResponseBase[List[EnhanceResponse]])
async def enhance_batch(
    requests: List[EnhanceRequest],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    ปรับปรุงหลาย Prompt พร้อมกัน (Batch enhance)
    
    - รองรับการปรับปรุงหลาย prompt ในคำขอเดียว
    - คืนค่าผลลัพธ์เป็นรายการ
    """
    results = []
    errors = []
    
    enhancer = PromptEnhancerService()
    
    for idx, req in enumerate(requests):
        try:
            if not req.original_prompt or len(req.original_prompt.strip()) < 10:
                errors.append({
                    "index": idx,
                    "error": "Prompt ต้องมีความยาวอย่างน้อย 10 ตัวอักษร"
                })
                continue
            
            enhancement_result = await enhancer.enhance(
                prompt=req.original_prompt,
                goal=req.goal,
                context=req.context,
                enhancement_type=req.enhancement_type or "all"
            )
            
            suggestions = [
                EnhancementSuggestion(
                    type=s["type"],
                    description=s["description"],
                    priority=s.get("priority", "medium"),
                    example=s.get("example")
                )
                for s in enhancement_result["suggestions"]
            ]
            
            results.append(EnhanceResponse(
                original_prompt=req.original_prompt,
                enhanced_prompt=enhancement_result["enhanced_prompt"],
                improvements=enhancement_result["improvements"],
                suggestions=suggestions,
                quality_score=enhancement_result["quality_score"],
                enhancement_type=req.enhancement_type or "all",
                enhanced_at=enhancement_result["enhanced_at"]
            ))
            
        except Exception as e:
            errors.append({
                "index": idx,
                "error": str(e)
            })
    
    return ResponseBase(
        success=len(errors) == 0,
        message=f"ปรับปรุงสำเร็จ {len(results)}/{len(requests)} รายการ" + (f" (ข้อผิดพลาด: {len(errors)})" if errors else ""),
        data=results,
        errors=errors if errors else None
    )


@router.post("/templates", response_model=ResponseBase[dict])
async def get_enhancement_templates(
    goal: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    ดึงเทมเพลตสำหรับการปรับปรุง Prompt (Get enhancement templates)
    
    - รายการเทมเพลตสำหรับเป้าหมายต่างๆ
    - ตัวอย่าง prompt ที่ดี
    
    - **goal**: กรองตามเป้าหมาย (optional)
    """
    templates = {
        "data_generation": {
            "name": "การสร้างข้อมูลสังเคราะห์",
            "templates": [
                {
                    "name": "สร้างข้อมูลลูกค้า",
                    "template": "สร้างข้อมูลลูกค้าจำนวน {count} รายการ ประกอบด้วย: ชื่อ, อีเมล, เบอร์โทร, ที่อยู่, วันเกิด",
                    "example": "สร้างข้อมูลลูกค้าจำนวน 10 รายการ ประกอบด้วย: ชื่อ, อีเมล, เบอร์โทร, ที่อยู่, วันเกิด"
                },
                {
                    "name": "สร้างคำถาม-คำตอบ",
                    "template": "สร้างชุดคำถามและคำตอบจำนวน {count} คู่ เกี่ยวกับ {topic} ในระดับ {difficulty}",
                    "example": "สร้างชุดคำถามและคำตอบจำนวน 5 คู่ เกี่ยวกับ Machine Learning ในระดับปานกลาง"
                }
            ]
        },
        "question_answering": {
            "name": "การตอบคำถาม",
            "templates": [
                {
                    "name": "ตอบคำถามทั่วไป",
                    "template": "ตอบคำถามต่อไปนี้อย่างละเอียดและชัดเจน: {question}",
                    "example": "ตอบคำถามต่อไปนี้อย่างละเอียดและชัดเจน: อธิบายหลักการทำงานของ Neural Network"
                }
            ]
        },
        "code_generation": {
            "name": "การสร้างโค้ด",
            "templates": [
                {
                    "name": "สร้างฟังก์ชัน",
                    "template": "เขียนฟังก์ชัน {language} สำหรับ {purpose} พร้อมคำอธิบาย",
                    "example": "เขียนฟังก์ชัน Python สำหรับคำนวณ Fibonacci พร้อมคำอธิบาย"
                }
            ]
        }
    }
    
    # กรองตาม goal ถ้ามี
    if goal and goal in templates:
        filtered_templates = {goal: templates[goal]}
    else:
        filtered_templates = templates
    
    return ResponseBase(
        success=True,
        message="ดึงเทมเพลตสำเร็จ",
        data={
            "templates": filtered_templates,
            "total_templates": sum(len(t["templates"]) for t in filtered_templates.values())
        }
    )


@router.post("/compare", response_model=ResponseBase[dict])
async def compare_prompts(
    original: str,
    enhanced: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    เปรียบเทียบ Prompt ก่อนและหลังการปรับปรุง (Compare prompts)
    
    - แสดงความแตกต่างระหว่าง prompt
    - ให้คะแนนการปรับปรุง
    
    - **original**: Prompt ต้นฉบับ
    - **enhanced**: Prompt ที่ปรับปรุงแล้ว
    """
    if not original or not enhanced:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ต้องระบุทั้ง prompt ต้นฉบับและ prompt ที่ปรับปรุง"
        )
    
    try:
        enhancer = PromptEnhancerService()
        
        comparison = await enhancer.compare(original, enhanced)
        
        return ResponseBase(
            success=True,
            message="เปรียบเทียบ prompt สำเร็จ",
            data={
                "original_length": len(original),
                "enhanced_length": len(enhanced),
                "length_difference": len(enhanced) - len(original),
                "improvement_score": comparison["improvement_score"],
                "changes": comparison["changes"],
                "added_elements": comparison.get("added_elements", []),
                "removed_elements": comparison.get("removed_elements", []),
                "is_significant_improvement": comparison["improvement_score"] > 0.3
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"เกิดข้อผิดพลาดในการเปรียบเทียบ: {str(e)}"
        )
