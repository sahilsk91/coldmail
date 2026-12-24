import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
    TrendingUp,
    TrendingDown,
    Mail,
    Users,
    Megaphone,
    MousePointerClick,
    Eye,
    MessageSquare,
    ArrowUpRight,
    Zap,
    Activity
} from 'lucide-react'
import {
    AreaChart,
    Area,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
    BarChart,
    Bar
} from 'recharts'
import { getDashboard } from '../api'

// Demo data for charts (real data comes from API for stats cards)
// TODO: Replace with real historical API endpoint when available
const emailData = [
    { name: 'Mon', sent: 120, opened: 89, replied: 12 },
    { name: 'Tue', sent: 145, opened: 105, replied: 18 },
    { name: 'Wed', sent: 160, opened: 128, replied: 24 },
    { name: 'Thu', sent: 138, opened: 98, replied: 15 },
    { name: 'Fri', sent: 175, opened: 142, replied: 28 },
    { name: 'Sat', sent: 45, opened: 32, replied: 5 },
    { name: 'Sun', sent: 38, opened: 28, replied: 4 },
]

const campaignData = [
    { name: 'Q1 Outreach', sent: 2500, opened: 1875, replied: 312 },
    { name: 'Product Launch', sent: 1800, opened: 1260, replied: 198 },
    { name: 'Winter Sale', sent: 3200, opened: 2240, replied: 416 },
    { name: 'Follow Up', sent: 890, opened: 623, replied: 89 },
]

function StatCard({ title, value, change, changeType, icon: Icon, gradient }) {
    const isPositive = changeType === 'positive'

    return (
        <motion.div
            className="stat-card group"
            whileHover={{ y: -4 }}
            transition={{ duration: 0.2 }}
        >
            <div className="flex items-start justify-between mb-4">
                <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${gradient}`}>
                    <Icon className="w-6 h-6 text-white" />
                </div>
                <div className={`flex items-center gap-1 text-sm ${isPositive ? 'text-green-400' : 'text-red-400'}`}>
                    {isPositive ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                    <span>{change}</span>
                </div>
            </div>
            <h3 className="text-3xl font-bold mb-1">{value}</h3>
            <p className="text-white/50 text-sm">{title}</p>

            {/* Hover effect */}
            <div className="absolute inset-0 rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none">
                <div className="absolute inset-0 rounded-2xl bg-gradient-to-r from-primary-500/10 to-transparent" />
            </div>
        </motion.div>
    )
}

function CustomTooltip({ active, payload, label }) {
    if (active && payload && payload.length) {
        return (
            <div className="custom-tooltip">
                <p className="font-medium mb-2">{label}</p>
                {payload.map((entry, index) => (
                    <div key={index} className="flex items-center gap-2 text-sm">
                        <div
                            className="w-2 h-2 rounded-full"
                            style={{ backgroundColor: entry.color }}
                        />
                        <span className="text-white/60">{entry.name}:</span>
                        <span className="font-medium">{entry.value}</span>
                    </div>
                ))}
            </div>
        )
    }
    return null
}

function RecentActivity() {
    const activities = [
        { type: 'sent', message: 'Email sent to john@company.com', time: '2 min ago', campaign: 'Q1 Outreach' },
        { type: 'opened', message: 'sarah@startup.io opened your email', time: '5 min ago', campaign: 'Product Launch' },
        { type: 'replied', message: 'Reply from mike@enterprise.com', time: '12 min ago', campaign: 'Q1 Outreach' },
        { type: 'sent', message: '15 emails sent in batch', time: '18 min ago', campaign: 'Winter Sale' },
        { type: 'opened', message: 'lisa@agency.co clicked a link', time: '25 min ago', campaign: 'Follow Up' },
    ]

    const getIcon = (type) => {
        switch (type) {
            case 'sent': return <Mail className="w-4 h-4" />
            case 'opened': return <Eye className="w-4 h-4" />
            case 'replied': return <MessageSquare className="w-4 h-4" />
            default: return <Activity className="w-4 h-4" />
        }
    }

    const getColor = (type) => {
        switch (type) {
            case 'sent': return 'bg-blue-500/20 text-blue-400'
            case 'opened': return 'bg-green-500/20 text-green-400'
            case 'replied': return 'bg-purple-500/20 text-purple-400'
            default: return 'bg-white/10 text-white/60'
        }
    }

    return (
        <div className="card">
            <div className="flex items-center justify-between mb-6">
                <h3 className="text-lg font-semibold">Recent Activity</h3>
                <button className="text-sm text-primary-400 hover:text-primary-300 transition-colors">
                    View all
                </button>
            </div>
            <div className="space-y-4">
                {activities.map((activity, index) => (
                    <motion.div
                        key={index}
                        className="flex items-start gap-3"
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: index * 0.1 }}
                    >
                        <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${getColor(activity.type)}`}>
                            {getIcon(activity.type)}
                        </div>
                        <div className="flex-1 min-w-0">
                            <p className="text-sm text-white/80 truncate">{activity.message}</p>
                            <div className="flex items-center gap-2 mt-1">
                                <span className="text-xs text-white/40">{activity.time}</span>
                                <span className="text-xs text-white/20">•</span>
                                <span className="text-xs text-primary-400">{activity.campaign}</span>
                            </div>
                        </div>
                    </motion.div>
                ))}
            </div>
        </div>
    )
}

export default function Dashboard() {
    const navigate = useNavigate()
    const [stats, setStats] = useState(null)
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        getDashboard()
            .then(setStats)
            .catch(console.error)
            .finally(() => setLoading(false))
    }, [])

    return (
        <div className="space-y-8">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-bold mb-2">Dashboard</h1>
                    <p className="text-white/50">Welcome back! Here's what's happening with your campaigns.</p>
                </div>
                <button onClick={() => navigate('/campaigns')} className="btn-primary flex items-center gap-2">
                    <Zap className="w-4 h-4" />
                    New Campaign
                </button>
            </div>

            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <StatCard
                    title="Emails Sent Today"
                    value={stats?.emails_sent_today || 0}
                    change="+12.5%"
                    changeType="positive"
                    icon={Mail}
                    gradient="bg-gradient-to-br from-blue-500 to-cyan-500"
                />
                <StatCard
                    title="Open Rate"
                    value={`${stats?.open_rate || 0}%`}
                    change="+4.2%"
                    changeType="positive"
                    icon={Eye}
                    gradient="bg-gradient-to-br from-green-500 to-emerald-500"
                />
                <StatCard
                    title="Reply Rate"
                    value={`${stats?.reply_rate || 0}%`}
                    change="+2.1%"
                    changeType="positive"
                    icon={MessageSquare}
                    gradient="bg-gradient-to-br from-purple-500 to-pink-500"
                />
                <StatCard
                    title="Active Campaigns"
                    value={stats?.campaigns?.active || 0}
                    change="+1"
                    changeType="positive"
                    icon={Megaphone}
                    gradient="bg-gradient-to-br from-orange-500 to-red-500"
                />
            </div>

            {/* Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Email Performance Chart */}
                <div className="lg:col-span-2 card">
                    <div className="flex items-center justify-between mb-6">
                        <div>
                            <h3 className="text-lg font-semibold mb-1">Email Performance</h3>
                            <p className="text-sm text-white/50">Sent vs Opened vs Replied</p>
                        </div>
                        <div className="flex items-center gap-4">
                            <div className="flex items-center gap-2">
                                <div className="w-3 h-3 rounded-full bg-blue-500" />
                                <span className="text-sm text-white/60">Sent</span>
                            </div>
                            <div className="flex items-center gap-2">
                                <div className="w-3 h-3 rounded-full bg-green-500" />
                                <span className="text-sm text-white/60">Opened</span>
                            </div>
                            <div className="flex items-center gap-2">
                                <div className="w-3 h-3 rounded-full bg-purple-500" />
                                <span className="text-sm text-white/60">Replied</span>
                            </div>
                        </div>
                    </div>
                    <div className="h-[300px]">
                        <ResponsiveContainer width="100%" height="100%">
                            <AreaChart data={emailData}>
                                <defs>
                                    <linearGradient id="colorSent" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                                    </linearGradient>
                                    <linearGradient id="colorOpened" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#10b981" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                                    </linearGradient>
                                    <linearGradient id="colorReplied" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                                    </linearGradient>
                                </defs>
                                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                                <XAxis
                                    dataKey="name"
                                    stroke="rgba(255,255,255,0.3)"
                                    tick={{ fill: 'rgba(255,255,255,0.5)', fontSize: 12 }}
                                />
                                <YAxis
                                    stroke="rgba(255,255,255,0.3)"
                                    tick={{ fill: 'rgba(255,255,255,0.5)', fontSize: 12 }}
                                />
                                <Tooltip content={<CustomTooltip />} />
                                <Area type="monotone" dataKey="sent" stroke="#3b82f6" strokeWidth={2} fill="url(#colorSent)" />
                                <Area type="monotone" dataKey="opened" stroke="#10b981" strokeWidth={2} fill="url(#colorOpened)" />
                                <Area type="monotone" dataKey="replied" stroke="#8b5cf6" strokeWidth={2} fill="url(#colorReplied)" />
                            </AreaChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Recent Activity */}
                <RecentActivity />
            </div>

            {/* Campaign Performance */}
            <div className="card">
                <div className="flex items-center justify-between mb-6">
                    <div>
                        <h3 className="text-lg font-semibold mb-1">Campaign Performance</h3>
                        <p className="text-sm text-white/50">Compare your active campaigns</p>
                    </div>
                    <button onClick={() => navigate('/campaigns')} className="btn-secondary text-sm py-2">
                        View All Campaigns
                    </button>
                </div>
                <div className="h-[250px]">
                    <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={campaignData} barGap={8}>
                            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                            <XAxis
                                dataKey="name"
                                stroke="rgba(255,255,255,0.3)"
                                tick={{ fill: 'rgba(255,255,255,0.5)', fontSize: 12 }}
                            />
                            <YAxis
                                stroke="rgba(255,255,255,0.3)"
                                tick={{ fill: 'rgba(255,255,255,0.5)', fontSize: 12 }}
                            />
                            <Tooltip content={<CustomTooltip />} />
                            <Bar dataKey="sent" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                            <Bar dataKey="opened" fill="#10b981" radius={[4, 4, 0, 0]} />
                            <Bar dataKey="replied" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                        </BarChart>
                    </ResponsiveContainer>
                </div>
            </div>
        </div>
    )
}
