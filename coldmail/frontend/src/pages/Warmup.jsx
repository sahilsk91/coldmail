import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import {
    Flame,
    Shield,
    TrendingUp,
    Mail,
    Inbox,
    AlertTriangle,
    Play,
    Pause,
    RefreshCw,
    CheckCircle2,
    XCircle,
    Zap
} from 'lucide-react'

const API_BASE = '/api'

// Circular progress component for reputation score
function ReputationGauge({ score, size = 120 }) {
    const radius = (size - 12) / 2
    const circumference = 2 * Math.PI * radius
    const progress = (score / 100) * circumference

    const getColor = (score) => {
        if (score >= 80) return '#22c55e' // green
        if (score >= 60) return '#eab308' // yellow
        if (score >= 40) return '#f97316' // orange
        return '#ef4444' // red
    }

    const getLabel = (score) => {
        if (score >= 80) return 'Excellent'
        if (score >= 60) return 'Good'
        if (score >= 40) return 'Fair'
        return 'Poor'
    }

    return (
        <div className="relative" style={{ width: size, height: size }}>
            <svg className="transform -rotate-90" width={size} height={size}>
                {/* Background circle */}
                <circle
                    cx={size / 2}
                    cy={size / 2}
                    r={radius}
                    stroke="rgba(255,255,255,0.1)"
                    strokeWidth="8"
                    fill="none"
                />
                {/* Progress circle */}
                <motion.circle
                    cx={size / 2}
                    cy={size / 2}
                    r={radius}
                    stroke={getColor(score)}
                    strokeWidth="8"
                    fill="none"
                    strokeLinecap="round"
                    initial={{ strokeDasharray: circumference, strokeDashoffset: circumference }}
                    animate={{ strokeDashoffset: circumference - progress }}
                    transition={{ duration: 1, ease: "easeOut" }}
                />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="text-2xl font-bold">{Math.round(score)}%</span>
                <span className="text-xs text-white/50">{getLabel(score)}</span>
            </div>
        </div>
    )
}

function WarmupRateBadge({ rate }) {
    const getColor = (rate) => {
        if (rate >= 90) return 'from-green-500 to-emerald-500'
        if (rate >= 70) return 'from-yellow-500 to-orange-500'
        return 'from-red-500 to-rose-500'
    }

    return (
        <div className={`inline-flex items-center gap-2 px-4 py-2 rounded-full bg-gradient-to-r ${getColor(rate)} font-semibold`}>
            <Inbox className="w-4 h-4" />
            {rate}% Inbox Rate
        </div>
    )
}

function AccountWarmupCard({ account, onToggle }) {
    const [loading, setLoading] = useState(false)

    const handleToggle = async () => {
        setLoading(true)
        try {
            await fetch(`${API_BASE}/warmup/toggle/${account.id}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ enabled: !account.warmup_pool_enabled })
            })
            onToggle()
        } catch (err) {
            console.error(err)
        } finally {
            setLoading(false)
        }
    }

    return (
        <motion.div
            className="card group"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
        >
            <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                    <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${account.warmup_pool_enabled
                            ? 'bg-gradient-to-br from-orange-500 to-red-500'
                            : 'bg-white/10'
                        }`}>
                        <Flame className="w-6 h-6" />
                    </div>
                    <div>
                        <h4 className="font-medium">{account.email}</h4>
                        <p className="text-sm text-white/50">
                            {account.warmup_pool_enabled ? `Day ${account.warmup_day}` : 'Not in warmup'}
                        </p>
                    </div>
                </div>
                <button
                    onClick={handleToggle}
                    disabled={loading}
                    className={`px-4 py-2 rounded-lg font-medium transition-all ${account.warmup_pool_enabled
                            ? 'bg-red-500/20 text-red-400 hover:bg-red-500/30'
                            : 'bg-green-500/20 text-green-400 hover:bg-green-500/30'
                        }`}
                >
                    {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> :
                        account.warmup_pool_enabled ? 'Disable' : 'Enable'}
                </button>
            </div>

            {account.warmup_pool_enabled && (
                <>
                    <div className="flex items-center justify-center mb-4">
                        <ReputationGauge score={account.reputation_score} />
                    </div>

                    <div className="grid grid-cols-3 gap-2 text-center">
                        <div className="bg-white/5 rounded-lg p-3">
                            <p className="text-lg font-bold text-blue-400">{account.sent_24h}</p>
                            <p className="text-xs text-white/50">Sent 24h</p>
                        </div>
                        <div className="bg-white/5 rounded-lg p-3">
                            <p className="text-lg font-bold text-green-400">{account.received_24h}</p>
                            <p className="text-xs text-white/50">Received</p>
                        </div>
                        <div className="bg-white/5 rounded-lg p-3">
                            <p className="text-lg font-bold text-purple-400">{account.inbox_rate}%</p>
                            <p className="text-xs text-white/50">Inbox</p>
                        </div>
                    </div>
                </>
            )}

            {account.status === 'error' && (
                <div className="mt-4 p-3 bg-red-500/10 border border-red-500/30 rounded-lg flex items-center gap-2 text-red-400 text-sm">
                    <AlertTriangle className="w-4 h-4" />
                    Account has errors
                </div>
            )}
        </motion.div>
    )
}

export default function Warmup() {
    const [data, setData] = useState(null)
    const [loading, setLoading] = useState(true)
    const [running, setRunning] = useState(false)

    const fetchData = async () => {
        try {
            const res = await fetch(`${API_BASE}/warmup/overview`)
            const json = await res.json()
            setData(json)
        } catch (err) {
            console.error(err)
        } finally {
            setLoading(false)
        }
    }

    useEffect(() => {
        fetchData()
        // Refresh every 30 seconds
        const interval = setInterval(fetchData, 30000)
        return () => clearInterval(interval)
    }, [])

    const runWarmupCycle = async () => {
        setRunning(true)
        try {
            await fetch(`${API_BASE}/warmup/run`, { method: 'POST' })
            await fetchData()
        } catch (err) {
            console.error(err)
        } finally {
            setRunning(false)
        }
    }

    if (loading) {
        return (
            <div className="space-y-6">
                <div className="h-8 w-48 bg-white/5 rounded animate-pulse" />
                <div className="grid grid-cols-4 gap-4">
                    {[1, 2, 3, 4].map(i => (
                        <div key={i} className="h-32 bg-white/5 rounded-xl animate-pulse" />
                    ))}
                </div>
            </div>
        )
    }

    return (
        <div className="space-y-8">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-bold mb-2 flex items-center gap-3">
                        <Flame className="w-8 h-8 text-orange-500" />
                        Warmup Network
                    </h1>
                    <p className="text-white/50">Build sender reputation by having your accounts email each other</p>
                </div>
                <button
                    onClick={runWarmupCycle}
                    disabled={running || data?.accounts_in_pool < 2}
                    className="btn-primary flex items-center gap-2"
                >
                    {running ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                    Run Warmup Cycle
                </button>
            </div>

            {/* Overview Stats */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <motion.div
                    className="card text-center"
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                >
                    <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center mx-auto mb-3">
                        <Flame className="w-7 h-7" />
                    </div>
                    <p className="text-3xl font-bold">{data?.accounts_in_pool || 0}</p>
                    <p className="text-sm text-white/50">Accounts in Pool</p>
                    <p className="text-xs text-white/30 mt-1">of {data?.total_accounts || 0} total</p>
                </motion.div>

                <motion.div
                    className="card text-center"
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.1 }}
                >
                    <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-blue-500 to-cyan-500 flex items-center justify-center mx-auto mb-3">
                        <Mail className="w-7 h-7" />
                    </div>
                    <p className="text-3xl font-bold">{data?.emails_sent_24h || 0}</p>
                    <p className="text-sm text-white/50">Emails Sent (24h)</p>
                </motion.div>

                <motion.div
                    className="card text-center"
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.2 }}
                >
                    <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-green-500 to-emerald-500 flex items-center justify-center mx-auto mb-3">
                        <Inbox className="w-7 h-7" />
                    </div>
                    <p className="text-3xl font-bold text-green-400">{data?.overall_inbox_rate || 0}%</p>
                    <p className="text-sm text-white/50">Inbox Placement</p>
                </motion.div>

                <motion.div
                    className="card text-center"
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.3 }}
                >
                    <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center mx-auto mb-3">
                        <Shield className="w-7 h-7" />
                    </div>
                    <p className="text-3xl font-bold text-purple-400">
                        {data?.accounts?.length > 0
                            ? Math.round(data.accounts.filter(a => a.warmup_pool_enabled).reduce((sum, a) => sum + a.reputation_score, 0) / Math.max(data.accounts_in_pool, 1))
                            : 0}%
                    </p>
                    <p className="text-sm text-white/50">Avg Reputation</p>
                </motion.div>
            </div>

            {/* Warmup Rate Banner */}
            {data?.accounts_in_pool >= 2 && (
                <motion.div
                    className="card bg-gradient-to-r from-orange-500/10 to-red-500/10 border-orange-500/30"
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                >
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-4">
                            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center">
                                <Zap className="w-8 h-8" />
                            </div>
                            <div>
                                <h3 className="text-xl font-bold mb-1">Warmup Active</h3>
                                <p className="text-white/60">
                                    {data.accounts_in_pool} accounts warming up • {data.emails_sent_24h} emails exchanged today
                                </p>
                            </div>
                        </div>
                        <WarmupRateBadge rate={data.overall_inbox_rate} />
                    </div>
                </motion.div>
            )}

            {/* Warning if < 2 accounts */}
            {data?.accounts_in_pool < 2 && (
                <motion.div
                    className="card bg-yellow-500/10 border-yellow-500/30"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                >
                    <div className="flex items-center gap-4">
                        <AlertTriangle className="w-8 h-8 text-yellow-500" />
                        <div>
                            <h3 className="font-semibold text-yellow-500">Need More Accounts</h3>
                            <p className="text-white/60">
                                Warmup network requires at least 2 accounts. Enable warmup on more accounts below.
                            </p>
                        </div>
                    </div>
                </motion.div>
            )}

            {/* Accounts Grid */}
            <div>
                <h2 className="text-xl font-bold mb-4">Your Accounts</h2>
                {data?.accounts?.length > 0 ? (
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {data.accounts.map(account => (
                            <AccountWarmupCard
                                key={account.id}
                                account={account}
                                onToggle={fetchData}
                            />
                        ))}
                    </div>
                ) : (
                    <div className="card text-center py-12">
                        <Mail className="w-12 h-12 text-white/20 mx-auto mb-4" />
                        <p className="text-white/50">No accounts found. Add email accounts first.</p>
                    </div>
                )}
            </div>

            {/* How It Works */}
            <div className="card">
                <h3 className="text-lg font-semibold mb-4">How Warmup Works</h3>
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                    {[
                        { icon: Mail, title: '1. Send', desc: 'Accounts send realistic emails to each other' },
                        { icon: Inbox, title: '2. Receive', desc: 'Emails land in inbox (or spam)' },
                        { icon: CheckCircle2, title: '3. Engage', desc: 'Auto-open, reply, mark important' },
                        { icon: TrendingUp, title: '4. Build Rep', desc: 'Sender reputation improves over time' },
                    ].map((step, i) => (
                        <div key={i} className="text-center">
                            <div className="w-12 h-12 rounded-xl bg-white/5 flex items-center justify-center mx-auto mb-3">
                                <step.icon className="w-6 h-6 text-primary-400" />
                            </div>
                            <h4 className="font-medium mb-1">{step.title}</h4>
                            <p className="text-sm text-white/50">{step.desc}</p>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    )
}
