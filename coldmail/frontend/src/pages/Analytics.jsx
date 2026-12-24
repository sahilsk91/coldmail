import { useState, useEffect } from 'react'
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, BarChart, Bar } from 'recharts'
import { getDashboard, getCampaigns } from '../api'
import { TrendingUp, Mail, Eye, MousePointerClick, MessageSquare, AlertTriangle, Loader2 } from 'lucide-react'

const COLORS = ['#3b82f6', '#10b981', '#8b5cf6', '#ef4444']

function CustomTooltip({ active, payload, label }) {
    if (!active || !payload) return null
    return (
        <div className="glass rounded-lg p-3 text-sm">
            <p className="font-medium mb-2">{label}</p>
            {payload.map((e, i) => (
                <div key={i} className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full" style={{ backgroundColor: e.color }} />
                    <span className="text-white/60">{e.name}:</span>
                    <span className="font-medium">{e.value}</span>
                </div>
            ))}
        </div>
    )
}

export default function Analytics() {
    const [stats, setStats] = useState(null)
    const [campaigns, setCampaigns] = useState([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        Promise.all([
            getDashboard(),
            getCampaigns()
        ])
            .then(([dashData, campData]) => {
                setStats(dashData)
                setCampaigns(campData || [])
            })
            .catch(console.error)
            .finally(() => setLoading(false))
    }, [])

    if (loading) {
        return (
            <div className="flex items-center justify-center h-64">
                <Loader2 className="w-8 h-8 animate-spin text-primary-500" />
            </div>
        )
    }

    // Real stats from API
    const totalSent = stats?.emails_sent_total || 0
    const openRate = stats?.open_rate || 0
    const replyRate = stats?.reply_rate || 0
    const clickRate = stats?.click_rate || 0
    const bounceRate = stats?.bounce_rate || 0

    const pieData = [
        { name: 'Opened', value: openRate },
        { name: 'Clicked', value: clickRate },
        { name: 'Replied', value: replyRate },
        { name: 'Bounced', value: bounceRate },
    ].filter(d => d.value > 0)

    // Campaign performance from real data
    const campaignData = campaigns.slice(0, 5).map(c => ({
        name: c.name?.substring(0, 15) || 'Campaign',
        sent: c.stats?.emails_sent || 0,
        opened: c.stats?.emails_opened || 0,
        replied: c.stats?.emails_replied || 0,
    }))

    return (
        <div className="space-y-8">
            <div>
                <h1 className="text-3xl font-bold mb-2">Analytics</h1>
                <p className="text-white/50">Track your email performance and engagement.</p>
            </div>

            {/* Real Stats from API */}
            <div className="grid grid-cols-5 gap-4">
                <div className="stat-card">
                    <Mail className="w-8 h-8 text-blue-400 mb-3" />
                    <p className="text-2xl font-bold">{totalSent.toLocaleString()}</p>
                    <p className="text-sm text-white/50">Total Sent</p>
                </div>
                <div className="stat-card">
                    <Eye className="w-8 h-8 text-green-400 mb-3" />
                    <p className="text-2xl font-bold">{openRate}%</p>
                    <p className="text-sm text-white/50">Open Rate</p>
                </div>
                <div className="stat-card">
                    <MousePointerClick className="w-8 h-8 text-orange-400 mb-3" />
                    <p className="text-2xl font-bold">{clickRate}%</p>
                    <p className="text-sm text-white/50">Click Rate</p>
                </div>
                <div className="stat-card">
                    <MessageSquare className="w-8 h-8 text-purple-400 mb-3" />
                    <p className="text-2xl font-bold">{replyRate}%</p>
                    <p className="text-sm text-white/50">Reply Rate</p>
                </div>
                <div className="stat-card">
                    <AlertTriangle className="w-8 h-8 text-red-400 mb-3" />
                    <p className="text-2xl font-bold">{bounceRate}%</p>
                    <p className="text-sm text-white/50">Bounce Rate</p>
                </div>
            </div>

            <div className="grid grid-cols-3 gap-6">
                {/* Campaign Performance - Real Data */}
                <div className="col-span-2 card">
                    <h3 className="text-lg font-semibold mb-6">Campaign Performance</h3>
                    {campaignData.length > 0 ? (
                        <div className="h-[300px]">
                            <ResponsiveContainer width="100%" height="100%">
                                <BarChart data={campaignData} barGap={8}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                                    <XAxis dataKey="name" stroke="rgba(255,255,255,0.3)" tick={{ fill: 'rgba(255,255,255,0.5)', fontSize: 12 }} />
                                    <YAxis stroke="rgba(255,255,255,0.3)" tick={{ fill: 'rgba(255,255,255,0.5)', fontSize: 12 }} />
                                    <Tooltip content={<CustomTooltip />} />
                                    <Bar dataKey="sent" fill="#3b82f6" radius={[4, 4, 0, 0]} name="Sent" />
                                    <Bar dataKey="opened" fill="#10b981" radius={[4, 4, 0, 0]} name="Opened" />
                                    <Bar dataKey="replied" fill="#8b5cf6" radius={[4, 4, 0, 0]} name="Replied" />
                                </BarChart>
                            </ResponsiveContainer>
                        </div>
                    ) : (
                        <div className="h-[300px] flex items-center justify-center text-white/40">
                            <div className="text-center">
                                <Mail className="w-12 h-12 mx-auto mb-4 opacity-50" />
                                <p>No campaign data yet</p>
                                <p className="text-sm">Start sending emails to see analytics</p>
                            </div>
                        </div>
                    )}
                </div>

                {/* Engagement Breakdown - Real Data */}
                <div className="card">
                    <h3 className="text-lg font-semibold mb-6">Engagement Breakdown</h3>
                    {pieData.length > 0 ? (
                        <>
                            <div className="h-[200px]">
                                <ResponsiveContainer width="100%" height="100%">
                                    <PieChart>
                                        <Pie data={pieData} cx="50%" cy="50%" innerRadius={50} outerRadius={80} paddingAngle={5} dataKey="value">
                                            {pieData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                                        </Pie>
                                        <Tooltip />
                                    </PieChart>
                                </ResponsiveContainer>
                            </div>
                            <div className="grid grid-cols-2 gap-2 mt-4">
                                {pieData.map((d, i) => (
                                    <div key={d.name} className="flex items-center gap-2 text-sm">
                                        <div className="w-3 h-3 rounded-full" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                                        <span className="text-white/60">{d.name}</span>
                                        <span className="ml-auto font-medium">{d.value}%</span>
                                    </div>
                                ))}
                            </div>
                        </>
                    ) : (
                        <div className="h-[200px] flex items-center justify-center text-white/40">
                            <p>No engagement data yet</p>
                        </div>
                    )}
                </div>
            </div>

            {/* Account Overview - Real Data */}
            <div className="card">
                <h3 className="text-lg font-semibold mb-4">Account Overview</h3>
                <div className="grid grid-cols-4 gap-4">
                    <div className="bg-white/5 rounded-xl p-4 text-center">
                        <p className="text-3xl font-bold text-blue-400">{stats?.accounts?.total || 0}</p>
                        <p className="text-sm text-white/50">Total Accounts</p>
                    </div>
                    <div className="bg-white/5 rounded-xl p-4 text-center">
                        <p className="text-3xl font-bold text-green-400">{stats?.accounts?.active || 0}</p>
                        <p className="text-sm text-white/50">Active</p>
                    </div>
                    <div className="bg-white/5 rounded-xl p-4 text-center">
                        <p className="text-3xl font-bold text-orange-400">{stats?.accounts?.warming || 0}</p>
                        <p className="text-sm text-white/50">Warming Up</p>
                    </div>
                    <div className="bg-white/5 rounded-xl p-4 text-center">
                        <p className="text-3xl font-bold text-purple-400">{stats?.campaigns?.total || 0}</p>
                        <p className="text-sm text-white/50">Campaigns</p>
                    </div>
                </div>
                <div className="mt-4 p-4 bg-white/5 rounded-xl">
                    <div className="flex justify-between items-center">
                        <span className="text-white/60">Emails sent today</span>
                        <span className="font-bold text-xl">{stats?.emails_sent_today || 0}</span>
                    </div>
                    <div className="flex justify-between items-center mt-2">
                        <span className="text-white/60">Total contacts</span>
                        <span className="font-bold text-xl">{stats?.contacts_total || 0}</span>
                    </div>
                </div>
            </div>
        </div>
    )
}
