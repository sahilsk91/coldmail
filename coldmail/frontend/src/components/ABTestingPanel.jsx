import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
    FlaskConical, Plus, Trash2, Trophy, BarChart3,
    ChevronDown, ChevronUp, Loader2, Sparkles
} from 'lucide-react'

const API_BASE = 'http://localhost:8000/api'

export default function ABTestingPanel({ stepId, stepNumber }) {
    const [variants, setVariants] = useState([])
    const [loading, setLoading] = useState(true)
    const [showPanel, setShowPanel] = useState(false)
    const [creating, setCreating] = useState(false)
    const [stats, setStats] = useState(null)

    const fetchVariants = async () => {
        try {
            const res = await fetch(`${API_BASE}/ab-testing/steps/${stepId}/variants`)
            if (res.ok) {
                const data = await res.json()
                setVariants(data)
                setShowPanel(data.length > 0)
            }
        } catch (err) {
            console.error('Failed to fetch variants:', err)
        }
        setLoading(false)
    }

    const fetchStats = async () => {
        try {
            const res = await fetch(`${API_BASE}/ab-testing/steps/${stepId}/stats`)
            if (res.ok) {
                setStats(await res.json())
            }
        } catch (err) {
            console.error('Failed to fetch stats:', err)
        }
    }

    useEffect(() => {
        if (stepId) {
            fetchVariants()
            fetchStats()
        }
    }, [stepId])

    const createVariant = async () => {
        setCreating(true)
        try {
            const variantName = variants.length === 0 ? 'A' : String.fromCharCode(65 + variants.length)
            const res = await fetch(`${API_BASE}/ab-testing/steps/${stepId}/variants`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    variant_name: variantName,
                    subject: `Variant ${variantName} subject`,
                    body: `Variant ${variantName} body content`,
                    weight: 50
                })
            })
            if (res.ok) {
                fetchVariants()
            }
        } catch (err) {
            console.error('Failed to create variant:', err)
        }
        setCreating(false)
    }

    const updateVariant = async (variantId, updates) => {
        try {
            await fetch(`${API_BASE}/ab-testing/variants/${variantId}`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(updates)
            })
            fetchVariants()
        } catch (err) {
            console.error('Failed to update variant:', err)
        }
    }

    const deleteVariant = async (variantId) => {
        if (!confirm('Delete this variant?')) return
        try {
            await fetch(`${API_BASE}/ab-testing/variants/${variantId}`, {
                method: 'DELETE'
            })
            fetchVariants()
        } catch (err) {
            console.error('Failed to delete variant:', err)
        }
    }

    const determineWinner = async () => {
        try {
            const res = await fetch(`${API_BASE}/ab-testing/steps/${stepId}/determine-winner`, {
                method: 'POST'
            })
            if (res.ok) {
                fetchVariants()
                fetchStats()
            } else {
                const err = await res.json()
                alert(err.detail || 'Need more data to determine winner')
            }
        } catch (err) {
            console.error('Failed to determine winner:', err)
        }
    }

    if (loading) {
        return (
            <div className="p-4 border border-white/10 rounded-lg bg-white/5">
                <Loader2 className="w-5 h-5 animate-spin text-primary-500" />
            </div>
        )
    }

    return (
        <div className="mt-4 border border-white/10 rounded-lg bg-white/5 overflow-hidden">
            {/* Header */}
            <button
                onClick={() => setShowPanel(!showPanel)}
                className="w-full p-4 flex items-center justify-between hover:bg-white/5 transition-colors"
            >
                <div className="flex items-center gap-2">
                    <FlaskConical className="w-4 h-4 text-purple-400" />
                    <span className="font-medium">A/B Testing</span>
                    {variants.length > 0 && (
                        <span className="text-xs bg-purple-500/20 text-purple-400 px-2 py-0.5 rounded-full">
                            {variants.length} variants
                        </span>
                    )}
                    {stats?.winner && (
                        <span className="text-xs bg-green-500/20 text-green-400 px-2 py-0.5 rounded-full flex items-center gap-1">
                            <Trophy className="w-3 h-3" /> Winner: {stats.winner}
                        </span>
                    )}
                </div>
                {showPanel ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </button>

            {/* Content */}
            <AnimatePresence>
                {showPanel && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        className="border-t border-white/10"
                    >
                        <div className="p-4 space-y-4">
                            {/* Stats Summary */}
                            {stats && stats.total_sent > 0 && (
                                <div className="grid grid-cols-3 gap-4 p-3 bg-white/5 rounded-lg">
                                    <div className="text-center">
                                        <p className="text-2xl font-bold text-blue-400">{stats.total_sent}</p>
                                        <p className="text-xs text-white/50">Total Sent</p>
                                    </div>
                                    <div className="text-center">
                                        <p className="text-2xl font-bold text-green-400">
                                            {variants.reduce((sum, v) => sum + v.open_count, 0)}
                                        </p>
                                        <p className="text-xs text-white/50">Total Opens</p>
                                    </div>
                                    <div className="text-center">
                                        <p className="text-2xl font-bold text-purple-400">
                                            {variants.reduce((sum, v) => sum + v.reply_count, 0)}
                                        </p>
                                        <p className="text-xs text-white/50">Total Replies</p>
                                    </div>
                                </div>
                            )}

                            {/* Variants */}
                            <div className="space-y-3">
                                {variants.map((variant, idx) => (
                                    <VariantCard
                                        key={variant.id}
                                        variant={variant}
                                        onUpdate={(updates) => updateVariant(variant.id, updates)}
                                        onDelete={() => deleteVariant(variant.id)}
                                    />
                                ))}
                            </div>

                            {/* Actions */}
                            <div className="flex gap-2">
                                <button
                                    onClick={createVariant}
                                    disabled={creating || variants.length >= 5}
                                    className="btn-secondary flex items-center gap-2 text-sm"
                                >
                                    {creating ? (
                                        <Loader2 className="w-4 h-4 animate-spin" />
                                    ) : (
                                        <Plus className="w-4 h-4" />
                                    )}
                                    Add Variant
                                </button>

                                {variants.length >= 2 && stats?.total_sent >= 50 && (
                                    <button
                                        onClick={determineWinner}
                                        className="btn-primary flex items-center gap-2 text-sm"
                                    >
                                        <Trophy className="w-4 h-4" />
                                        Determine Winner
                                    </button>
                                )}
                            </div>

                            {variants.length < 2 && (
                                <p className="text-sm text-white/40 flex items-center gap-2">
                                    <Sparkles className="w-4 h-4" />
                                    Add at least 2 variants to start A/B testing
                                </p>
                            )}
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    )
}

function VariantCard({ variant, onUpdate, onDelete }) {
    const [editing, setEditing] = useState(false)
    const [subject, setSubject] = useState(variant.subject)
    const [body, setBody] = useState(variant.body)
    const [weight, setWeight] = useState(variant.weight)

    const handleSave = () => {
        onUpdate({ subject, body, weight })
        setEditing(false)
    }

    const openRate = variant.send_count > 0
        ? ((variant.open_count / variant.send_count) * 100).toFixed(1)
        : 0

    const replyRate = variant.send_count > 0
        ? ((variant.reply_count / variant.send_count) * 100).toFixed(1)
        : 0

    return (
        <div className={`border rounded-lg p-4 transition-colors ${variant.is_winner
                ? 'border-green-500/50 bg-green-500/10'
                : 'border-white/10 bg-white/5'
            }`}>
            <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-2">
                    <span className="w-8 h-8 rounded-lg bg-primary-500/20 text-primary-400 flex items-center justify-center font-bold">
                        {variant.variant_name}
                    </span>
                    {variant.is_winner && (
                        <span className="text-xs bg-green-500/20 text-green-400 px-2 py-0.5 rounded-full flex items-center gap-1">
                            <Trophy className="w-3 h-3" /> Winner
                        </span>
                    )}
                </div>
                <div className="flex items-center gap-2">
                    <div className="flex items-center gap-4 text-sm">
                        <span className="text-white/50">
                            {variant.send_count} sent
                        </span>
                        <span className="text-green-400">
                            {openRate}% open
                        </span>
                        <span className="text-purple-400">
                            {replyRate}% reply
                        </span>
                    </div>
                    <button
                        onClick={onDelete}
                        className="p-1 hover:bg-red-500/20 rounded text-red-400 transition-colors"
                    >
                        <Trash2 className="w-4 h-4" />
                    </button>
                </div>
            </div>

            {editing ? (
                <div className="space-y-3">
                    <div>
                        <label className="text-xs text-white/50 mb-1 block">Subject</label>
                        <input
                            type="text"
                            className="input-field text-sm"
                            value={subject}
                            onChange={(e) => setSubject(e.target.value)}
                        />
                    </div>
                    <div>
                        <label className="text-xs text-white/50 mb-1 block">Body</label>
                        <textarea
                            className="input-field text-sm min-h-[100px]"
                            value={body}
                            onChange={(e) => setBody(e.target.value)}
                        />
                    </div>
                    <div className="flex items-center gap-4">
                        <div className="flex-1">
                            <label className="text-xs text-white/50 mb-1 block">Weight (%)</label>
                            <input
                                type="number"
                                className="input-field text-sm w-24"
                                min={1}
                                max={100}
                                value={weight}
                                onChange={(e) => setWeight(parseInt(e.target.value))}
                            />
                        </div>
                        <div className="flex gap-2 pt-5">
                            <button onClick={() => setEditing(false)} className="btn-secondary text-sm">
                                Cancel
                            </button>
                            <button onClick={handleSave} className="btn-primary text-sm">
                                Save
                            </button>
                        </div>
                    </div>
                </div>
            ) : (
                <div onClick={() => setEditing(true)} className="cursor-pointer hover:bg-white/5 rounded p-2 -m-2">
                    <p className="text-sm font-medium mb-1">{variant.subject}</p>
                    <p className="text-sm text-white/50 line-clamp-2">{variant.body}</p>
                    <p className="text-xs text-white/30 mt-2">Weight: {variant.weight}% • Click to edit</p>
                </div>
            )}
        </div>
    )
}
