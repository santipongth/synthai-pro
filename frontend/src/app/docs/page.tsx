'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { MainLayout } from '@/components/layout/MainLayout';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Search,
  BookOpen,
  Code,
  FileText,
  Video,
  ExternalLink,
  ChevronRight,
  MessageSquare,
  Sparkles,
  Zap,
  Database,
  Brain,
  Shield,
  Users,
  Terminal,
} from 'lucide-react';

const docCategories = [
  {
    title: 'เริ่มต้นใช้งาน',
    icon: Zap,
    color: 'text-amber-600',
    bgColor: 'bg-amber-50',
    articles: [
      { title: 'แนะนำ SynthAI Pro', desc: 'เรียนรู้เกี่ยวกับแพลตฟอร์ม', tag: 'beginner' },
      { title: 'การสร้างบัญชี', desc: 'เริ่มต้นด้วยการสร้างบัญชีฟรี', tag: 'beginner' },
      { title: 'ทัวร์แรกของคุณ', desc: 'แนะนำฟีเจอร์หลัก', tag: 'beginner' },
    ],
  },
  {
    title: 'การสร้างชุดข้อมูล',
    icon: Database,
    color: 'text-blue-600',
    bgColor: 'bg-blue-50',
    articles: [
      { title: 'วิธีสร้างชุดข้อมูล', desc: 'ขั้นตอนการสร้างชุดข้อมูล AI', tag: 'guide' },
      { title: 'การออกแบบ Schema', desc: 'กำหนดโครงสร้างข้อมูล', tag: 'advanced' },
      { title: 'Prompt Engineering', desc: 'เทคนิคการเขียน prompt', tag: 'advanced' },
      { title: 'ใช้ Knowledge Base', desc: 'เพิ่มข้อมูลอ้างอิง', tag: 'guide' },
    ],
  },
  {
    title: 'การตรวจสอบ HITL',
    icon: Users,
    color: 'text-emerald-600',
    bgColor: 'bg-emerald-50',
    articles: [
      { title: 'แนะนำ HITL', desc: 'Human-in-the-Loop คืออะไร', tag: 'guide' },
      { title: 'แนวทางการตรวจสอบ', desc: 'มาตรฐานการตรวจสอบ', tag: 'guide' },
      { title: 'การจัดการทีมตรวจสอบ', desc: 'ตั้งค่าทีมและสิทธิ์', tag: 'advanced' },
    ],
  },
  {
    title: 'API & Integration',
    icon: Code,
    color: 'text-purple-600',
    bgColor: 'bg-purple-50',
    articles: [
      { title: 'เริ่มต้นใช้งาน API', desc: 'การตั้งค่าและการเรียกใช้', tag: 'api' },
      { title: 'Authentication', desc: 'การยืนยันตัวตน', tag: 'api' },
      { title: 'Endpoints', desc: 'รายการ API endpoints', tag: 'reference' },
      { title: 'Webhooks', desc: 'รับการแจ้งเตือนแบบเรียลไทม์', tag: 'advanced' },
    ],
  },
  {
    title: 'โมเดล AI',
    icon: Brain,
    color: 'text-pink-600',
    bgColor: 'bg-pink-50',
    articles: [
      { title: 'เลือกโมเดลที่เหมาะสม', desc: 'เปรียบเทียบโมเดลต่าง ๆ', tag: 'guide' },
      { title: 'Fine-tuning', desc: 'การปรับแต่งโมเดล', tag: 'advanced' },
      { title: 'ประเมินผลโมเดล', desc: 'วัดประสิทธิภาพ', tag: 'guide' },
    ],
  },
  {
    title: 'ความปลอดภัย',
    icon: Shield,
    color: 'text-red-600',
    bgColor: 'bg-red-50',
    articles: [
      { title: 'การรักษาความปลอดภัยข้อมูล', desc: 'มาตรการรักษาความปลอดภัย', tag: 'security' },
      { title: 'การจัดการสิทธิ์', desc: 'RBAC และการควบคุมการเข้าถึง', tag: 'security' },
      { title: 'Compliance', desc: 'การปฏิบัติตามกฎระเบียบ', tag: 'security' },
    ],
  },
];

const quickLinks = [
  { title: 'API Reference', icon: Code, href: '#', color: 'text-purple-600', bg: 'bg-purple-50', external: false },
  { title: 'API Playground', icon: Terminal, href: '/docs/playground', color: 'text-indigo-600', bg: 'bg-indigo-50', external: false },
  { title: 'Video Tutorials', icon: Video, href: '#', color: 'text-blue-600', bg: 'bg-blue-50', external: false },
  { title: 'Community', icon: MessageSquare, href: '#', color: 'text-emerald-600', bg: 'bg-emerald-50', external: false },
  { title: 'Status Page', icon: Zap, href: '#', color: 'text-amber-600', bg: 'bg-amber-50', external: false },
];

const tagVariantMap: Record<string, string> = {
  beginner: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  guide: 'bg-blue-50 text-blue-700 border-blue-200',
  advanced: 'bg-purple-50 text-purple-700 border-purple-200',
  api: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  reference: 'bg-gray-100 text-gray-700 border-gray-200',
  security: 'bg-red-50 text-red-700 border-red-200',
};

export default function DocsPage() {
  const [searchQuery, setSearchQuery] = useState('');

  return (
    <MainLayout
      title="เอกสาร"
      subtitle="เรียนรู้วิธีใช้งาน SynthAI Pro"
    >
      {/* Hero */}
      <div className="text-center mb-12">
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-blue-50 text-blue-600 text-sm font-medium mb-4">
          <BookOpen className="w-4 h-4" />
          เอกสารและคู่มือ
        </div>
        <h1 className="text-4xl font-bold text-gray-900 mb-4">
          ยินดีต้อนรับสู่เอกสาร
        </h1>
        <p className="text-gray-500 text-lg mb-8 max-w-2xl mx-auto">
          ค้นหาคำตอบสำหรับคำถามของคุณ เรียนรู้วิธีใช้งานฟีเจอร์ต่าง ๆ และสำรวจตัวอย่างโค้ด
        </p>
        <div className="relative max-w-xl mx-auto">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
          <Input
            placeholder="ค้นหาเอกสาร..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-12 h-14 text-lg rounded-2xl shadow-sm"
          />
        </div>
      </div>

      {/* Quick Links */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-12">
        {quickLinks.map((link, index) => (
          <Link
            key={index}
            href={link.href}
            className="flex items-center gap-3 p-4 rounded-xl bg-white border border-gray-200 hover:border-blue-300 hover:shadow-sm transition-all group"
          >
            <div className={`w-9 h-9 rounded-lg ${link.bg} flex items-center justify-center flex-shrink-0 group-hover:scale-110 transition-transform`}>
              <link.icon className={`w-5 h-5 ${link.color}`} />
            </div>
            <span className="text-gray-800 font-medium text-sm">{link.title}</span>
            <ExternalLink className="w-3.5 h-3.5 text-gray-400 ml-auto opacity-0 group-hover:opacity-100 transition-opacity" />
          </Link>
        ))}
      </div>

      {/* Doc Categories */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {docCategories.map((category, index) => (
          <Card key={index} className="overflow-hidden hover:shadow-md transition-shadow">
            <CardHeader className="pb-3">
              <div className="flex items-center gap-3">
                <div className={`w-10 h-10 rounded-xl ${category.bgColor} flex items-center justify-center`}>
                  <category.icon className={`w-5 h-5 ${category.color}`} />
                </div>
                <CardTitle className="text-base">{category.title}</CardTitle>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-1">
                {category.articles.map((article, idx) => (
                  <a
                    key={idx}
                    href="#"
                    className="flex items-start gap-3 p-2.5 rounded-lg hover:bg-gray-50 transition-colors group"
                  >
                    <FileText className="w-4 h-4 text-gray-400 mt-0.5 flex-shrink-0 group-hover:text-blue-500 transition-colors" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-gray-800 font-medium group-hover:text-blue-600 transition-colors">
                        {article.title}
                      </p>
                      <p className="text-xs text-gray-400">{article.desc}</p>
                    </div>
                    <span className={`text-[10px] px-2 py-0.5 rounded-full border font-medium flex-shrink-0 ${tagVariantMap[article.tag] || 'bg-gray-100 text-gray-600 border-gray-200'}`}>
                      {article.tag}
                    </span>
                  </a>
                ))}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Help Section */}
      <div className="mt-12 p-8 rounded-2xl bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-100">
        <div className="flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center shadow-lg">
              <Sparkles className="w-8 h-8 text-white" />
            </div>
            <div>
              <h3 className="text-xl font-bold text-gray-900">ต้องการความช่วยเหลือเพิ่มเติม?</h3>
              <p className="text-gray-500 mt-0.5">ติดต่อทีมสนับสนุนของเรา พร้อมช่วยเหลือทุกวัน</p>
            </div>
          </div>
          <div className="flex gap-3">
            <Button variant="outline" className="bg-white">
              <MessageSquare className="w-4 h-4 mr-2" />
              แชทกับเรา
            </Button>
            <Button className="bg-blue-600 hover:bg-blue-700 text-white">
              <BookOpen className="w-4 h-4 mr-2" />
              ดูคำถามที่พบบ่อย
            </Button>
          </div>
        </div>
      </div>
    </MainLayout>
  );
}
