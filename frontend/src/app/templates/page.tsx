"use client";

import { useState } from "react";
import {
  Search, Plus, Star, Tag, ArrowRight, Zap, BookOpen, Code,
  DollarSign, HeartPulse, ShoppingBag, GraduationCap, Users, MessageSquare,
} from "lucide-react";
import { MainLayout } from "@/components/layout/MainLayout";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { useRouter } from "next/navigation";
import { toast } from "sonner";

// System template library (hardcoded until backend has /templates endpoint)
const SYSTEM_TEMPLATES = [
  {
    id: "thai-ner",
    name: "Thai NER Dataset",
    description: "สร้างข้อมูลการรู้จำนิติบุคคลภาษาไทย (Named Entity Recognition)",
    category: "ner",
    tags: ["NLP", "Thai", "NER"],
    usage_count: 1250,
    system_prompt:
      "คุณเป็นผู้เชี่ยวชาญด้านการสร้างข้อมูล NER สำหรับภาษาไทย สร้างประโยคภาษาไทยพร้อมระบุ Entity ประเภทต่างๆ ได้แก่ PERSON, ORG, LOC, DATE, MONEY",
    schema_definition: [
      { name: "sentence", type: "string", description: "ประโยคภาษาไทย" },
      { name: "entities", type: "array", description: "รายการ entities ที่พบ" },
    ],
  },
  {
    id: "thai-qa",
    name: "Thai Q&A Pairs",
    description: "สร้างคู่คำถาม-คำตอบภาษาไทยสำหรับการฝึกโมเดล QA",
    category: "qa",
    tags: ["QA", "Thai", "Instruction"],
    usage_count: 980,
    system_prompt:
      "สร้างคู่คำถาม-คำตอบภาษาไทยที่หลากหลายและมีคุณภาพสูง คำถามควรครอบคลุมหัวข้อทั่วไปและมีความชัดเจน คำตอบควรถูกต้องและครบถ้วน",
    schema_definition: [
      { name: "question", type: "string", description: "คำถาม" },
      { name: "answer", type: "string", description: "คำตอบ" },
      { name: "context", type: "string", description: "บริบทเพิ่มเติม (ถ้ามี)" },
    ],
  },
  {
    id: "sentiment-analysis",
    name: "Sentiment Analysis",
    description: "สร้างข้อมูลการวิเคราะห์ความรู้สึกภาษาไทย",
    category: "sentiment",
    tags: ["Sentiment", "Thai", "Classification"],
    usage_count: 750,
    system_prompt:
      "สร้างข้อความภาษาไทยที่แสดงความรู้สึกต่างๆ พร้อม label: positive, negative, neutral",
    schema_definition: [
      { name: "text", type: "string", description: "ข้อความ" },
      { name: "sentiment", type: "string", description: "positive | negative | neutral" },
      { name: "confidence", type: "number", description: "ความเชื่อมั่น 0-1" },
    ],
  },
  {
    id: "summarization",
    name: "Text Summarization",
    description: "สร้างคู่ข้อความ-บทสรุปสำหรับฝึกโมเดลสรุปเนื้อหา",
    category: "summarization",
    tags: ["Summarization", "Thai"],
    usage_count: 620,
    system_prompt:
      "สร้างบทความภาษาไทยพร้อมบทสรุปที่กระชับและถูกต้อง ความยาวบทสรุปควรประมาณ 20-30% ของบทความต้นฉบับ",
    schema_definition: [
      { name: "article", type: "string", description: "บทความต้นฉบับ" },
      { name: "summary", type: "string", description: "บทสรุป" },
    ],
  },
  {
    id: "translation",
    name: "Thai-English Translation",
    description: "สร้างคู่ประโยคแปลภาษาไทย-อังกฤษ",
    category: "translation",
    tags: ["Translation", "Thai", "English"],
    usage_count: 890,
    system_prompt:
      "สร้างคู่ประโยคแปลภาษาไทย-อังกฤษที่ถูกต้องตามไวยากรณ์และธรรมชาติ ครอบคลุมหัวข้อหลากหลาย",
    schema_definition: [
      { name: "thai", type: "string", description: "ประโยคภาษาไทย" },
      { name: "english", type: "string", description: "ประโยคภาษาอังกฤษ" },
    ],
  },
  {
    id: "code-generation",
    name: "Code Generation",
    description: "สร้างคู่ instruction-code สำหรับฝึก code LLM",
    category: "code",
    tags: ["Code", "Python", "Programming"],
    usage_count: 540,
    system_prompt:
      "สร้างคำสั่ง (instruction) และโค้ด Python ที่สอดคล้องกัน โค้ดควรถูกต้องและมี comment อธิบาย",
    schema_definition: [
      { name: "instruction", type: "string", description: "คำสั่งที่ต้องการ" },
      { name: "code", type: "string", description: "โค้ด Python" },
      { name: "explanation", type: "string", description: "คำอธิบาย" },
    ],
  },
  {
    id: "healthcare-qa",
    name: "Healthcare Q&A",
    description: "สร้างข้อมูลคำถาม-คำตอบด้านสุขภาพภาษาไทย",
    category: "healthcare",
    tags: ["Healthcare", "Medical", "Thai"],
    usage_count: 330,
    system_prompt:
      "สร้างคู่คำถาม-คำตอบด้านสุขภาพและการแพทย์ทั่วไปภาษาไทย ข้อมูลต้องถูกต้องและปลอดภัย ไม่ควรแนะนำการวินิจฉัยโรคเอง",
    schema_definition: [
      { name: "question", type: "string", description: "คำถามด้านสุขภาพ" },
      { name: "answer", type: "string", description: "คำตอบ" },
      { name: "disclaimer", type: "string", description: "คำเตือน/ข้อจำกัด" },
    ],
  },
  {
    id: "finance-analysis",
    name: "Financial Analysis",
    description: "สร้างข้อมูลการวิเคราะห์ทางการเงินภาษาไทย",
    category: "finance",
    tags: ["Finance", "Thai", "Analysis"],
    usage_count: 280,
    system_prompt:
      "สร้างข้อมูลการวิเคราะห์ทางการเงินภาษาไทย รวมถึงการวิเคราะห์หุ้น กองทุน และสถานการณ์เศรษฐกิจ",
    schema_definition: [
      { name: "topic", type: "string", description: "หัวข้อการวิเคราะห์" },
      { name: "analysis", type: "string", description: "เนื้อหาการวิเคราะห์" },
      { name: "recommendation", type: "string", description: "คำแนะนำ" },
    ],
  },
];

const CATEGORY_ICONS: Record<string, React.ReactNode> = {
  ner: <Tag className="h-4 w-4" />,
  qa: <MessageSquare className="h-4 w-4" />,
  sentiment: <Star className="h-4 w-4" />,
  summarization: <BookOpen className="h-4 w-4" />,
  translation: <ArrowRight className="h-4 w-4" />,
  code: <Code className="h-4 w-4" />,
  healthcare: <HeartPulse className="h-4 w-4" />,
  finance: <DollarSign className="h-4 w-4" />,
  ecommerce: <ShoppingBag className="h-4 w-4" />,
  education: <GraduationCap className="h-4 w-4" />,
  hr: <Users className="h-4 w-4" />,
  general: <Zap className="h-4 w-4" />,
};

const CATEGORIES = [
  { value: "all", label: "ทั้งหมด" },
  { value: "ner", label: "NER" },
  { value: "qa", label: "Q&A" },
  { value: "sentiment", label: "Sentiment" },
  { value: "summarization", label: "Summarization" },
  { value: "translation", label: "Translation" },
  { value: "code", label: "Code" },
  { value: "healthcare", label: "Healthcare" },
  { value: "finance", label: "Finance" },
];

export default function TemplatesPage() {
  const router = useRouter();
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("all");

  const filteredTemplates = SYSTEM_TEMPLATES.filter((t) => {
    const matchesSearch =
      !searchQuery ||
      t.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      t.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
      t.tags.some((tag) => tag.toLowerCase().includes(searchQuery.toLowerCase()));

    const matchesCategory =
      selectedCategory === "all" || t.category === selectedCategory;

    return matchesSearch && matchesCategory;
  });

  const handleUseTemplate = (template: (typeof SYSTEM_TEMPLATES)[0]) => {
    const params = new URLSearchParams({
      templateId: template.id,
      templateName: template.name,
      systemPrompt: template.system_prompt,
    });
    router.push(`/generate?${params.toString()}`);
    toast.success(`ใช้ template "${template.name}"`);
  };

  return (
    <MainLayout
      title="Template Library"
      subtitle="เทมเพลตสำหรับสร้างข้อมูลสังเคราะห์คุณภาพสูง"
    >
      <div className="space-y-6">
        {/* Search */}
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
            <Input
              placeholder="ค้นหา template..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-9 bg-white border-gray-200 text-gray-900 placeholder:text-gray-400"
            />
          </div>
        </div>

        {/* Category filter buttons */}
        <div className="flex gap-2 overflow-x-auto pb-2 scrollbar-hide">
          {CATEGORIES.map((cat) => (
            <Button
              key={cat.value}
              variant={selectedCategory === cat.value ? "default" : "outline"}
              size="sm"
              onClick={() => setSelectedCategory(cat.value)}
              className={
                selectedCategory === cat.value
                  ? "bg-blue-600 hover:bg-blue-700 text-white whitespace-nowrap"
                  : "border-gray-200 text-gray-600 hover:text-gray-900 hover:bg-gray-100 whitespace-nowrap"
              }
            >
              {cat.label}
            </Button>
          ))}
        </div>

        {/* Stats */}
        <div className="text-gray-500 text-sm">
          แสดง {filteredTemplates.length} จาก {SYSTEM_TEMPLATES.length} templates
        </div>

        {/* Template grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredTemplates.map((template) => (
            <Card
              key={template.id}
              className="hover:shadow-md hover:border-blue-200 transition-all group"
            >
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-2">
                    <div className="p-1.5 rounded-lg bg-blue-50 text-blue-600">
                      {CATEGORY_ICONS[template.category] || <Zap className="h-4 w-4" />}
                    </div>
                    <div>
                      <CardTitle className="text-gray-900 text-sm">{template.name}</CardTitle>
                    </div>
                  </div>
                  <Badge variant="outline" className="border-gray-200 text-gray-500 text-xs">
                    {template.usage_count.toLocaleString()} ใช้งาน
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <CardDescription className="text-gray-500 text-xs leading-relaxed">
                  {template.description}
                </CardDescription>

                <div className="flex flex-wrap gap-1">
                  {template.tags.map((tag) => (
                    <Badge
                      key={tag}
                      variant="outline"
                      className="border-gray-200 text-gray-500 text-xs px-1.5 py-0"
                    >
                      {tag}
                    </Badge>
                  ))}
                </div>

                <div className="text-xs text-gray-400">
                  {template.schema_definition.length} fields:{" "}
                  {template.schema_definition.map((f) => f.name).join(", ")}
                </div>

                <Button
                  onClick={() => handleUseTemplate(template)}
                  size="sm"
                  className="w-full bg-blue-600 hover:bg-blue-700 text-white"
                >
                  <Plus className="h-3.5 w-3.5 mr-1.5" />
                  ใช้ Template นี้
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>

        {filteredTemplates.length === 0 && (
          <div className="text-center py-12">
            <Search className="h-12 w-12 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-500">ไม่พบ template ที่ตรงกับการค้นหา</p>
          </div>
        )}
      </div>
    </MainLayout>
  );
}
