import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
    Plus,
    Megaphone,
    MoreVertical,
    Trash2,
    Play,
    Pause,
    BarChart3,
    Mail,
    Eye,
    MessageSquare,
    X,
    ChevronRight
} from 'lucide-react'
import { getCampaigns, createCampaign, deleteCampaign, startCampaign, pauseCampaign } from '../api'

function Modal({ isOpen, onClose, title, children }) {
    if (!isOpen) return null

    return (
        <AnimatePresence>
            <motion.div
                className="fixed inset-0 z-50 flex items-center justify-center p-4"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
            >
                <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
                <motion.div
                    className="relative w-full max-w-lg card"
                    initial={{ scale: 0.9, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    exit={{ scale: 0.9, opacity: 0 }}
                >
                    <div className="flex items-center justify-between mb-6">
                        <h2 className="text-xl font-semibold">{title}</h2>
                        <button onClick={onClose} className="p-2 hover:bg-white/10 rounded-lg transition-colors">
                            <X className="w-5 h-5" />
                        </button>
                    </div>
                    {children}
                </motion.div>
            </motion.div>
        </AnimatePresence>
    )
}

function CreateCampaignModal({ isOpen, onClose, onSuccess }) {
    const [formData, setFormData] = useState({
        name: '',
        description: '',
        timezone: 'UTC',
        send_window_start: 9,
        send_window_end: 17,
        weekdays_only: true,
        track_opens: true,
        track_clicks: true
    })
    const [loading, setLoading] = useState(false)

    const handleSubmit = async (e) => {
        e.preventDefault()
        setLoading(true)
        try {
            await createCampaign(formData)
            onSuccess()
            onClose()
            setFormData({ name: '', description: '', timezone: 'UTC', send_window_start: 9, send_window_end: 17, weekdays_only: true, track_opens: true, track_clicks: true })
        } catch (err) {
            console.error(err)
        } finally {
            setLoading(false)
        }
    }

    return (
        <Modal isOpen={isOpen} onClose={onClose} title="Create Campaign">
            <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                    <label className="block text-sm text-white/60 mb-2">Campaign Name</label>
                    <input
                        type="text"
                        className="input-field"
                        placeholder="Q1 Outreach"
                        value={formData.name}
                        onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                        required
                    />
                </div>

                <div>
                    <label className="block text-sm text-white/60 mb-2">Description</label>
                    <textarea
                        className="input-field min-h-[80px]"
                        placeholder="Brief description..."
                        value={formData.description}
                        onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    />
                </div>

                <div className="grid grid-cols-3 gap-4">
                    <div>
                        <label className="block text-sm text-white/60 mb-2">Start Hour</label>
                        <input
                            type="number"
                            className="input-field"
                            min="0"
                            max="23"
                            value={formData.send_window_start}
                            onChange={(e) => setFormData({ ...formData, send_window_start: parseInt(e.target.value) })}
                        />
                    </div>
                    <div>
                        <label className="block text-sm text-white/60 mb-2">End Hour</label>
                        <input
                            type="number"
                            className="input-field"
                            min="0"
                            max="23"
                            value={formData.send_window_end}
                            onChange={(e) => setFormData({ ...formData, send_window_end: parseInt(e.target.value) })}
                        />
                    </div>
                    <div>
                        <label className="block text-sm text-white/60 mb-2">Timezone</label>
                        <select
                            className="input-field"
                            value={formData.timezone}
                            onChange={(e) => setFormData({ ...formData, timezone: e.target.value })}
                        >
                            <option value="UTC">UTC</option>
                            <option value="America/New_York">EST</option>
                            <option value="America/Los_Angeles">PST</option>
                            <option value="Europe/London">GMT</option>
                            <option value="Asia/Kolkata">IST</option>
                        </select>
                    </div>
                </div>

                <div className="flex flex-wrap gap-4">
                    <label className="flex items-center gap-2 cursor-pointer">
                        <input
                            type="checkbox"
                            checked={formData.weekdays_only}
                            onChange={(e) => setFormData({ ...formData, weekdays_only: e.target.checked })}
                            className="w-4 h-4 rounded"
                        />
                        <span className="text-sm">Weekdays only</span>
                    </label>
                    <label className="flex items-center gap-2 cursor-pointer">
                        <input
                            type="checkbox"
                            checked={formData.track_opens}
                            onChange={(e) => setFormData({ ...formData, track_opens: e.target.checked })}
                            className="w-4 h-4 rounded"
                        />
                        <span className="text-sm">Track opens</span>
                    </label>
                    <label className="flex items-center gap-2 cursor-pointer">
                        <input
                            type="checkbox"
                            checked={formData.track_clicks}
                            onChange={(e) => setFormData({ ...formData, track_clicks: e.target.checked })}
                            className="w-4 h-4 rounded"
                        />
                        <span className="text-sm">Track clicks</span>
                    </label>
                </div>

                <div className="flex gap-3 pt-4">
                    <button type="button" onClick={onClose} className="btn-secondary flex-1">
                        Cancel
                    </button>
                    <button type="submit" disabled={loading} className="btn-primary flex-1">
                        {loading ? 'Creating...' : 'Create Campaign'}
                    </button>
                </div>
            </form>
        </Modal>
    )
}

function CampaignCard({ campaign, onRefresh }) {
    const navigate = useNavigate()
    const [menuOpen, setMenuOpen] = useState(false)

    const getStatusBadge = () => {
        switch (campaign.status) {
            case 'active':
                return <span className="badge-success">Active</span>
            case 'draft':
                return <span className="badge-neutral">Draft</span>
            case 'paused':
                return <span className="badge-warning">Paused</span>
            case 'completed':
                return <span className="badge-info">Completed</span>
            default:
                return <span className="badge-neutral">{campaign.status}</span>
        }
    }

    const handleStartPause = async () => {
        if (campaign.status === 'active') {
            await pauseCampaign(campaign.id)
        } else {
            await startCampaign(campaign.id)
        }
        onRefresh()
    }

    const handleDelete = async () => {
        if (confirm('Are you sure you want to delete this campaign?')) {
            await deleteCampaign(campaign.id)
            onRefresh()
        }
    }

    const openRate = campaign.total_sent > 0
        ? Math.round((campaign.total_opened / campaign.total_sent) * 100)
        : 0

    const replyRate = campaign.total_sent > 0
        ? Math.round((campaign.total_replied / campaign.total_sent) * 100)
        : 0

    return (
        <motion.div
            className="card group cursor-pointer"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            whileHover={{ y: -4 }}
            onClick={() => navigate(`/campaigns/${campaign.id}`)}
        >
            <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                    <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-purple-500 to-pink-500 flex items-center justify-center">
                        <Megaphone className="w-6 h-6 text-white" />
                    </div>
                    <div>
                        <h3 className="font-semibold">{campaign.name}</h3>
                        <p className="text-sm text-white/50">{campaign.steps?.length || 0} steps</p>
                    </div>
                </div>
                <div className="relative" onClick={(e) => e.stopPropagation()}>
                    <button
                        onClick={() => setMenuOpen(!menuOpen)}
                        className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                    >
                        <MoreVertical className="w-5 h-5 text-white/60" />
                    </button>
                    {menuOpen && (
                        <div className="absolute right-0 top-full mt-2 w-48 glass rounded-xl py-2 z-10">
                            <button
                                onClick={handleStartPause}
                                className="w-full px-4 py-2 text-left text-sm hover:bg-white/10 flex items-center gap-2"
                            >
                                {campaign.status === 'active' ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                                {campaign.status === 'active' ? 'Pause' : 'Start'}
                            </button>
                            <button
                                onClick={handleDelete}
                                className="w-full px-4 py-2 text-left text-sm hover:bg-white/10 flex items-center gap-2 text-red-400"
                            >
                                <Trash2 className="w-4 h-4" /> Delete
                            </button>
                        </div>
                    )}
                </div>
            </div>

            <div className="flex items-center gap-2 mb-4">
                {getStatusBadge()}
            </div>

            <div className="grid grid-cols-3 gap-4 text-center">
                <div>
                    <div className="flex items-center justify-center gap-1 text-blue-400 mb-1">
                        <Mail className="w-4 h-4" />
                        <span className="font-semibold">{campaign.total_sent}</span>
                    </div>
                    <p className="text-xs text-white/40">Sent</p>
                </div>
                <div>
                    <div className="flex items-center justify-center gap-1 text-green-400 mb-1">
                        <Eye className="w-4 h-4" />
                        <span className="font-semibold">{openRate}%</span>
                    </div>
                    <p className="text-xs text-white/40">Open Rate</p>
                </div>
                <div>
                    <div className="flex items-center justify-center gap-1 text-purple-400 mb-1">
                        <MessageSquare className="w-4 h-4" />
                        <span className="font-semibold">{replyRate}%</span>
                    </div>
                    <p className="text-xs text-white/40">Reply Rate</p>
                </div>
            </div>

            <div className="mt-4 pt-4 border-t border-white/5 flex items-center justify-between text-sm text-white/40">
                <span>{campaign.total_contacts} contacts</span>
                <ChevronRight className="w-4 h-4" />
            </div>
        </motion.div>
    )
}

export default function Campaigns() {
    const [campaigns, setCampaigns] = useState([])
    const [loading, setLoading] = useState(true)
    const [showCreateModal, setShowCreateModal] = useState(false)

    const fetchCampaigns = async () => {
        try {
            const data = await getCampaigns()
            setCampaigns(data)
        } catch (err) {
            console.error(err)
        } finally {
            setLoading(false)
        }
    }

    useEffect(() => {
        fetchCampaigns()
    }, [])

    return (
        <div className="space-y-8">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-bold mb-2">Campaigns</h1>
                    <p className="text-white/50">Create and manage your email campaigns.</p>
                </div>
                <button onClick={() => setShowCreateModal(true)} className="btn-primary flex items-center gap-2">
                    <Plus className="w-4 h-4" />
                    New Campaign
                </button>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="glass rounded-xl p-4">
                    <p className="text-sm text-white/50 mb-1">Total Campaigns</p>
                    <p className="text-2xl font-bold">{campaigns.length}</p>
                </div>
                <div className="glass rounded-xl p-4">
                    <p className="text-sm text-white/50 mb-1">Active</p>
                    <p className="text-2xl font-bold text-green-400">
                        {campaigns.filter(c => c.status === 'active').length}
                    </p>
                </div>
                <div className="glass rounded-xl p-4">
                    <p className="text-sm text-white/50 mb-1">Drafts</p>
                    <p className="text-2xl font-bold text-white/60">
                        {campaigns.filter(c => c.status === 'draft').length}
                    </p>
                </div>
                <div className="glass rounded-xl p-4">
                    <p className="text-sm text-white/50 mb-1">Total Sent</p>
                    <p className="text-2xl font-bold text-blue-400">
                        {campaigns.reduce((sum, c) => sum + c.total_sent, 0)}
                    </p>
                </div>
            </div>

            {/* Campaigns Grid */}
            {loading ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {[1, 2, 3].map(i => (
                        <div key={i} className="card animate-pulse">
                            <div className="h-48 bg-white/5 rounded-xl" />
                        </div>
                    ))}
                </div>
            ) : campaigns.length === 0 ? (
                <div className="card text-center py-16">
                    <Megaphone className="w-16 h-16 text-white/20 mx-auto mb-4" />
                    <h3 className="text-xl font-semibold mb-2">No campaigns yet</h3>
                    <p className="text-white/50 mb-6">Create your first campaign to start reaching out.</p>
                    <button onClick={() => setShowCreateModal(true)} className="btn-primary">
                        Create Your First Campaign
                    </button>
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {campaigns.map(campaign => (
                        <CampaignCard key={campaign.id} campaign={campaign} onRefresh={fetchCampaigns} />
                    ))}
                </div>
            )}

            <CreateCampaignModal
                isOpen={showCreateModal}
                onClose={() => setShowCreateModal(false)}
                onSuccess={fetchCampaigns}
            />
        </div>
    )
}
