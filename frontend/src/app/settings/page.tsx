'use client';

import React, { useState, useEffect } from 'react';
import { MainLayout } from '@/components/layout/MainLayout';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Label } from '@/components/ui/label';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog';
import {
  User, Bell, Shield, Key, Save,
  Check, AlertTriangle, Eye, EyeOff, Plus, Trash2, Copy,
  Webhook, RefreshCw,
} from 'lucide-react';
import api, { endpoints } from '@/lib/api';
import { toast } from '@/components/ui/toast';

interface UserProfile {
  id: string;
  email: string;
  full_name: string | null;
  avatar_url: string | null;
  is_active: boolean;
}

interface ApiKey {
  id: string;
  name: string;
  key_prefix: string;
  permissions: string[];
  rate_limit: number;
  last_used_at: string | null;
  expires_at: string | null;
  is_expired: boolean;
  created_at: string;
}

interface WebhookItem {
  id: string;
  name: string;
  url: string;
  events: string[];
  is_active: boolean;
  last_triggered_at: string | null;
  created_at: string;
}

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState('profile');

  // Profile state
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [fullName, setFullName] = useState('');
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileSaved, setProfileSaved] = useState(false);

  // Security state
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [savingPassword, setSavingPassword] = useState(false);

  // API Keys state
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [apiKeys, setApiKeys] = useState<ApiKey[]>([]);
  const [loadingKeys, setLoadingKeys] = useState(false);
  const [createKeyDialogOpen, setCreateKeyDialogOpen] = useState(false);
  const [newKeyName, setNewKeyName] = useState('');
  const [newKeyAllowedIPs, setNewKeyAllowedIPs] = useState('');
  const [creatingKey, setCreatingKey] = useState(false);
  const [newKeyValue, setNewKeyValue] = useState<string | null>(null);
  const [showNewKey, setShowNewKey] = useState(false);

  // Webhooks state
  const [webhooks, setWebhooks] = useState<WebhookItem[]>([]);
  const [loadingWebhooks, setLoadingWebhooks] = useState(false);
  const [createWebhookDialogOpen, setCreateWebhookDialogOpen] = useState(false);
  const [newWebhook, setNewWebhook] = useState({ name: '', url: '', events: ['generation.completed', 'record.reviewed'] });
  const [creatingWebhook, setCreatingWebhook] = useState(false);

  useEffect(() => { fetchProfile(); }, []);

  useEffect(() => {
    if (activeTab === 'api' && !workspaceId) fetchWorkspace();
    if (activeTab === 'webhooks' && !workspaceId) fetchWorkspace();
  }, [activeTab]);

  useEffect(() => {
    if (workspaceId) {
      if (activeTab === 'api') fetchApiKeys();
      if (activeTab === 'webhooks') fetchWebhooks();
    }
  }, [workspaceId, activeTab]);

  const fetchProfile = async () => {
    try {
      const response = await api.get(endpoints.users.me);
      const user = response.data.data as UserProfile;
      setProfile(user);
      setFullName(user.full_name || '');
    } catch {}
  };

  const fetchWorkspace = async () => {
    try {
      const response = await api.get(endpoints.workspaces.list);
      // Workspaces returns {items, total} directly (no ResponseBase wrapper)
      const items = (response.data?.items ?? response.data) as { id: string }[];
      if (Array.isArray(items) && items.length > 0) setWorkspaceId(items[0].id);
    } catch {}
  };

  const fetchApiKeys = async () => {
    if (!workspaceId) return;
    setLoadingKeys(true);
    try {
      const response = await api.get(endpoints.apiKeys.list, { params: { workspace_id: workspaceId } });
      // ApiKeyListResponse: {items, total} direct (no ResponseBase)
      const data = response.data?.items ?? response.data ?? [];
      setApiKeys(Array.isArray(data) ? data : []);
    } catch {} finally { setLoadingKeys(false); }
  };

  const fetchWebhooks = async () => {
    if (!workspaceId) return;
    setLoadingWebhooks(true);
    try {
      const response = await api.get(endpoints.webhooks.list, { params: { workspace_id: workspaceId } });
      // WebhookListResponse: {items, total} direct (no ResponseBase)
      const data = response.data?.items ?? response.data ?? [];
      setWebhooks(Array.isArray(data) ? data : []);
    } catch {} finally { setLoadingWebhooks(false); }
  };

  const handleSaveProfile = async () => {
    setSavingProfile(true);
    try {
      await api.patch(endpoints.users.update, { full_name: fullName });
      setProfileSaved(true);
      toast({ title: 'บันทึกโปรไฟล์สำเร็จ' });
      setTimeout(() => setProfileSaved(false), 2000);
      fetchProfile();
    } catch {
      toast({ title: 'บันทึกไม่สำเร็จ', variant: 'destructive' });
    } finally { setSavingProfile(false); }
  };

  const handleChangePassword = async () => {
    if (newPassword !== confirmPassword) {
      toast({ title: 'รหัสผ่านใหม่ไม่ตรงกัน', variant: 'destructive' });
      return;
    }
    setSavingPassword(true);
    try {
      await api.post('/api/v1/users/me/change-password', { current_password: currentPassword, new_password: newPassword });
      toast({ title: 'เปลี่ยนรหัสผ่านสำเร็จ' });
      setCurrentPassword(''); setNewPassword(''); setConfirmPassword('');
    } catch (err: any) {
      const msg = err?.response?.data?.detail || 'เปลี่ยนรหัสผ่านไม่สำเร็จ';
      toast({ title: msg, variant: 'destructive' });
    } finally { setSavingPassword(false); }
  };

  const handleCreateApiKey = async () => {
    if (!newKeyName.trim() || !workspaceId) return;
    setCreatingKey(true);
    try {
      // workspace_id is a query param for this endpoint, not body
      const allowedIpsList = newKeyAllowedIPs.trim()
        ? newKeyAllowedIPs.split(',').map((ip) => ip.trim()).filter(Boolean)
        : [];
      const response = await api.post(
        `${endpoints.apiKeys.create}?workspace_id=${workspaceId}`,
        { name: newKeyName, permissions: ['read', 'write'], rate_limit: 1000, allowed_ips: allowedIpsList }
      );
      const created = (response.data?.data ?? response.data) as ApiKey & { key?: string };
      setNewKeyValue(created.key || null);
      setShowNewKey(true);
      fetchApiKeys();
      setNewKeyName('');
    } catch {
      toast({ title: 'สร้าง API Key ไม่สำเร็จ', variant: 'destructive' });
    } finally { setCreatingKey(false); }
  };

  const handleRevokeApiKey = async (id: string) => {
    if (!confirm('ยืนยันการยกเลิก API Key นี้?')) return;
    try {
      await api.delete(endpoints.apiKeys.revoke(id));
      toast({ title: 'ยกเลิก API Key สำเร็จ' });
      fetchApiKeys();
    } catch {
      toast({ title: 'ยกเลิกไม่สำเร็จ', variant: 'destructive' });
    }
  };

  const handleCreateWebhook = async () => {
    if (!newWebhook.name.trim() || !newWebhook.url.trim() || !workspaceId) return;
    setCreatingWebhook(true);
    try {
      // workspace_id is a query param for this endpoint, not body
      await api.post(
        `${endpoints.webhooks.create}?workspace_id=${workspaceId}`,
        { name: newWebhook.name, url: newWebhook.url, events: newWebhook.events, is_active: true }
      );
      toast({ title: 'สร้าง Webhook สำเร็จ' });
      setCreateWebhookDialogOpen(false);
      setNewWebhook({ name: '', url: '', events: ['generation.completed', 'record.reviewed'] });
      fetchWebhooks();
    } catch {
      toast({ title: 'สร้าง Webhook ไม่สำเร็จ', variant: 'destructive' });
    } finally { setCreatingWebhook(false); }
  };

  const handleDeleteWebhook = async (id: string) => {
    if (!confirm('ยืนยันการลบ Webhook นี้?')) return;
    try {
      await api.delete(endpoints.webhooks.delete(id));
      toast({ title: 'ลบ Webhook สำเร็จ' });
      fetchWebhooks();
    } catch {
      toast({ title: 'ลบไม่สำเร็จ', variant: 'destructive' });
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    toast({ title: 'คัดลอกสำเร็จ' });
  };

  return (
    <MainLayout title="ตั้งค่า" subtitle="จัดการการตั้งค่าบัญชีและระบบ">
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="mb-6">
          <TabsTrigger value="profile">โปรไฟล์</TabsTrigger>
          <TabsTrigger value="notifications">การแจ้งเตือน</TabsTrigger>
          <TabsTrigger value="security">ความปลอดภัย</TabsTrigger>
          <TabsTrigger value="api">API Keys</TabsTrigger>
          <TabsTrigger value="webhooks">Webhooks</TabsTrigger>
        </TabsList>

        {/* ─── Profile Tab ─── */}
        <TabsContent value="profile" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <User className="w-5 h-5 text-blue-500" />
                ข้อมูลส่วนตัว
              </CardTitle>
              <CardDescription>
                {profile ? `เข้าสู่ระบบในฐานะ ${profile.email}` : 'จัดการข้อมูลโปรไฟล์ของคุณ'}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label className="text-gray-700 mb-1.5 block">ชื่อ-นามสกุล</Label>
                <Input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="กรอกชื่อ-นามสกุล"
                />
              </div>
              <div>
                <Label className="text-gray-700 mb-1.5 block">อีเมล</Label>
                <Input type="email" value={profile?.email || ''} readOnly className="opacity-60" />
                <p className="text-xs text-gray-400 mt-1">ไม่สามารถเปลี่ยนอีเมลได้</p>
              </div>
            </CardContent>
          </Card>
          <div className="flex justify-end">
            <Button onClick={handleSaveProfile} disabled={savingProfile} className="bg-blue-600 hover:bg-blue-700">
              {profileSaved ? <Check className="w-4 h-4 mr-2" /> : <Save className="w-4 h-4 mr-2" />}
              {profileSaved ? 'บันทึกแล้ว' : 'บันทึกการเปลี่ยนแปลง'}
            </Button>
          </div>
        </TabsContent>

        {/* ─── Notifications Tab ─── */}
        <TabsContent value="notifications" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <Bell className="w-5 h-5 text-blue-500" />
                การแจ้งเตือน
              </CardTitle>
              <CardDescription>จัดการการแจ้งเตือนที่คุณต้องการรับ</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {[
                { label: 'ชุดข้อมูลเสร็จสมบูรณ์', desc: 'เมื่อการสร้างชุดข้อมูลเสร็จสิ้น', default: true },
                { label: 'รายการรอตรวจสอบ', desc: 'เมื่อมีรายการใหม่รอการตรวจสอบ', default: true },
                { label: 'รายงานประจำสัปดาห์', desc: 'ส่งรายงานสรุปทุกสัปดาห์', default: false },
              ].map((item, index) => (
                <div key={index} className="flex items-center justify-between p-3 rounded-lg bg-gray-50 border border-gray-100">
                  <div>
                    <p className="text-gray-900 font-medium">{item.label}</p>
                    <p className="text-sm text-gray-500">{item.desc}</p>
                  </div>
                  <input
                    type="checkbox"
                    defaultChecked={item.default}
                    className="w-5 h-5 rounded border-gray-300 bg-white text-blue-600"
                  />
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>

        {/* ─── Security Tab ─── */}
        <TabsContent value="security" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <Shield className="w-5 h-5 text-blue-500" />
                เปลี่ยนรหัสผ่าน
              </CardTitle>
              <CardDescription>ตั้งรหัสผ่านใหม่สำหรับบัญชีของคุณ</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label className="text-gray-700 mb-1.5 block">รหัสผ่านปัจจุบัน</Label>
                <Input type="password" value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)} placeholder="••••••••" />
              </div>
              <div>
                <Label className="text-gray-700 mb-1.5 block">รหัสผ่านใหม่</Label>
                <Input type="password" value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)} placeholder="••••••••" />
              </div>
              <div>
                <Label className="text-gray-700 mb-1.5 block">ยืนยันรหัสผ่านใหม่</Label>
                <Input type="password" value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)} placeholder="••••••••" />
              </div>
              <Button onClick={handleChangePassword} disabled={savingPassword || !currentPassword || !newPassword}
                className="bg-blue-600 hover:bg-blue-700">
                {savingPassword ? <RefreshCw className="w-4 h-4 mr-2 animate-spin" /> : <Shield className="w-4 h-4 mr-2" />}
                เปลี่ยนรหัสผ่าน
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ─── API Keys Tab ─── */}
        <TabsContent value="api" className="space-y-6">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle className="text-lg flex items-center gap-2">
                  <Key className="w-5 h-5 text-blue-500" />
                  API Keys
                </CardTitle>
                <CardDescription>จัดการ API Keys สำหรับการเข้าถึงแบบ programmatic</CardDescription>
              </div>
              <Button onClick={() => setCreateKeyDialogOpen(true)} disabled={!workspaceId}
                className="bg-blue-600 hover:bg-blue-700">
                <Plus className="w-4 h-4 mr-2" />
                สร้าง Key ใหม่
              </Button>
            </CardHeader>
            <CardContent>
              {!workspaceId ? (
                <p className="text-gray-500 text-sm text-center py-8">
                  กรุณาสร้าง Workspace ก่อนใช้งาน API Keys
                </p>
              ) : loadingKeys ? (
                <div className="space-y-3">
                  {[1, 2].map(i => (
                    <div key={i} className="h-16 rounded-lg bg-gray-100 animate-pulse" />
                  ))}
                </div>
              ) : apiKeys.length === 0 ? (
                <p className="text-gray-500 text-sm text-center py-8">
                  ยังไม่มี API Key กด "สร้าง Key ใหม่" เพื่อเริ่มต้น
                </p>
              ) : (
                <div className="space-y-3">
                  {apiKeys.map((key) => (
                    <div key={key.id} className="flex items-center justify-between p-4 rounded-lg bg-gray-50 border border-gray-200">
                      <div>
                        <div className="flex items-center gap-2">
                          <p className="text-gray-900 font-medium">{key.name}</p>
                          {key.is_expired && <Badge variant="destructive">หมดอายุ</Badge>}
                        </div>
                        <p className="text-sm text-gray-500 font-mono mt-1">{key.key_prefix}••••••••</p>
                        <div className="flex gap-3 mt-1 text-xs text-gray-400">
                          <span>สิทธิ์: {key.permissions.join(', ')}</span>
                          {key.last_used_at && <span>ใช้ล่าสุด: {new Date(key.last_used_at).toLocaleDateString('th-TH')}</span>}
                          <span>สร้าง: {new Date(key.created_at).toLocaleDateString('th-TH')}</span>
                        </div>
                      </div>
                      <Button variant="destructive" size="sm" onClick={() => handleRevokeApiKey(key.id)}>
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* New Key Dialog */}
          <Dialog open={createKeyDialogOpen} onOpenChange={(o) => { setCreateKeyDialogOpen(o); if (!o) { setNewKeyValue(null); setShowNewKey(false); } }}>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>สร้าง API Key ใหม่</DialogTitle>
              </DialogHeader>
              {newKeyValue ? (
                <div className="space-y-4">
                  <p className="text-amber-600 text-sm flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4" />
                    คัดลอก key นี้ไว้ทันที จะไม่แสดงอีก
                  </p>
                  <div className="flex gap-2">
                    <Input
                      type={showNewKey ? 'text' : 'password'}
                      value={newKeyValue}
                      readOnly
                      className="font-mono text-sm"
                    />
                    <Button variant="outline" size="icon" onClick={() => setShowNewKey(!showNewKey)}>
                      {showNewKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </Button>
                    <Button variant="outline" size="icon" onClick={() => copyToClipboard(newKeyValue)}>
                      <Copy className="w-4 h-4" />
                    </Button>
                  </div>
                  <DialogFooter>
                    <Button onClick={() => { setCreateKeyDialogOpen(false); setNewKeyValue(null); }}>
                      ปิด
                    </Button>
                  </DialogFooter>
                </div>
              ) : (
                <div className="space-y-4">
                  <div>
                    <Label className="text-gray-700 mb-1.5 block">ชื่อ Key</Label>
                    <Input
                      placeholder="เช่น Production API Key"
                      value={newKeyName}
                      onChange={(e) => setNewKeyName(e.target.value)}
                    />
                  </div>
                  <div>
                    <Label className="text-gray-700 mb-1.5 block">
                      IP Whitelist <span className="text-gray-400 font-normal text-xs">(ไม่จำเป็น)</span>
                    </Label>
                    <Input
                      placeholder="192.168.1.1, 10.0.0.0/8 (คั่นด้วย comma)"
                      value={newKeyAllowedIPs}
                      onChange={(e) => setNewKeyAllowedIPs(e.target.value)}
                    />
                    <p className="text-xs text-gray-400 mt-1">
                      ถ้าระบุ เฉพาะ IP เหล่านี้เท่านั้นที่จะใช้ key ได้ รองรับ CIDR notation
                    </p>
                  </div>
                  <DialogFooter>
                    <Button variant="outline" onClick={() => setCreateKeyDialogOpen(false)}>ยกเลิก</Button>
                    <Button onClick={handleCreateApiKey} disabled={creatingKey || !newKeyName.trim()}
                      className="bg-blue-600 hover:bg-blue-700">
                      {creatingKey ? 'กำลังสร้าง...' : 'สร้าง Key'}
                    </Button>
                  </DialogFooter>
                </div>
              )}
            </DialogContent>
          </Dialog>
        </TabsContent>

        {/* ─── Webhooks Tab ─── */}
        <TabsContent value="webhooks" className="space-y-6">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle className="text-lg flex items-center gap-2">
                  <Webhook className="w-5 h-5 text-blue-500" />
                  Webhooks
                </CardTitle>
                <CardDescription>รับการแจ้งเตือน event ผ่าน HTTP endpoint ของคุณ</CardDescription>
              </div>
              <Button onClick={() => setCreateWebhookDialogOpen(true)} disabled={!workspaceId}
                className="bg-blue-600 hover:bg-blue-700">
                <Plus className="w-4 h-4 mr-2" />
                เพิ่ม Webhook
              </Button>
            </CardHeader>
            <CardContent>
              {!workspaceId ? (
                <p className="text-gray-500 text-sm text-center py-8">
                  กรุณาสร้าง Workspace ก่อนใช้งาน Webhooks
                </p>
              ) : loadingWebhooks ? (
                <div className="space-y-3">
                  {[1, 2].map(i => <div key={i} className="h-16 rounded-lg bg-gray-100 animate-pulse" />)}
                </div>
              ) : webhooks.length === 0 ? (
                <p className="text-gray-500 text-sm text-center py-8">
                  ยังไม่มี Webhook กด "เพิ่ม Webhook" เพื่อเริ่มต้น
                </p>
              ) : (
                <div className="space-y-3">
                  {webhooks.map((wh) => (
                    <div key={wh.id} className="flex items-center justify-between p-4 rounded-lg bg-gray-50 border border-gray-200">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <p className="text-gray-900 font-medium">{wh.name}</p>
                          <Badge className={wh.is_active ? 'bg-emerald-50 text-emerald-600 border-emerald-200' : 'bg-gray-100 text-gray-500 border-gray-200'}>
                            {wh.is_active ? 'ใช้งาน' : 'ปิด'}
                          </Badge>
                        </div>
                        <p className="text-sm text-gray-500 truncate mt-1 flex items-center gap-1">
                          <ExternalLink className="w-3 h-3 flex-shrink-0" />
                          {wh.url}
                        </p>
                        <p className="text-xs text-gray-400 mt-1">
                          Events: {wh.events.join(', ')}
                        </p>
                      </div>
                      <Button variant="ghost" size="sm" className="text-red-500 hover:text-red-600 hover:bg-red-50 ml-3"
                        onClick={() => handleDeleteWebhook(wh.id)}>
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Create Webhook Dialog */}
          <Dialog open={createWebhookDialogOpen} onOpenChange={setCreateWebhookDialogOpen}>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>เพิ่ม Webhook</DialogTitle>
              </DialogHeader>
              <div className="space-y-4">
                <div>
                  <Label className="text-gray-700 mb-1.5 block">ชื่อ</Label>
                  <Input
                    placeholder="เช่น Notify Slack"
                    value={newWebhook.name}
                    onChange={(e) => setNewWebhook({ ...newWebhook, name: e.target.value })}
                  />
                </div>
                <div>
                  <Label className="text-gray-700 mb-1.5 block">URL</Label>
                  <Input
                    placeholder="https://hooks.example.com/..."
                    value={newWebhook.url}
                    onChange={(e) => setNewWebhook({ ...newWebhook, url: e.target.value })}
                  />
                </div>
                <div>
                  <Label className="text-gray-700 mb-2 block">Events</Label>
                  <div className="space-y-2">
                    {['generation.completed', 'generation.failed', 'record.reviewed', 'dataset.created'].map((event) => (
                      <label key={event} className="flex items-center gap-2 text-sm text-gray-700 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={newWebhook.events.includes(event)}
                          onChange={(e) => {
                            const events = e.target.checked
                              ? [...newWebhook.events, event]
                              : newWebhook.events.filter(ev => ev !== event);
                            setNewWebhook({ ...newWebhook, events });
                          }}
                          className="rounded border-gray-300 bg-white text-blue-600"
                        />
                        <code className="text-blue-600 text-xs">{event}</code>
                      </label>
                    ))}
                  </div>
                </div>
              </div>
              <DialogFooter>
                <Button variant="outline" onClick={() => setCreateWebhookDialogOpen(false)}>ยกเลิก</Button>
                <Button onClick={handleCreateWebhook} disabled={creatingWebhook || !newWebhook.name || !newWebhook.url}
                  className="bg-blue-600 hover:bg-blue-700">
                  {creatingWebhook ? 'กำลังสร้าง...' : 'เพิ่ม Webhook'}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </TabsContent>

      </Tabs>
    </MainLayout>
  );
}
