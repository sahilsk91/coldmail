import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
    Plus,
    Mail,
    MoreVertical,
    Trash2,
    Pause,
    Play,
    TestTube,
    CheckCircle,
    XCircle,
    AlertCircle,
    Flame,
    X
} from 'lucide-react'
import { getAccounts, createAccount, deleteAccount, testAccountSmtp, pauseAccount, resumeAccount } from '../api'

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

function AddAccountModal({ isOpen, onClose, onSuccess }) {
    const [formData, setFormData] = useState({
        email: '',
        smtp_host: '',
        smtp_port: 587,
        smtp_password: '',
        imap_host: '',
        daily_limit: 40,
        enable_warmup: false
    })
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState('')

    const handleSubmit = async (e) => {
        e.preventDefault()
        setLoading(true)
        setError('')

        try {
            await createAccount(formData)
            onSuccess()
            onClose()
            setFormData({ email: '', smtp_host: '', smtp_port: 587, smtp_password: '', imap_host: '', daily_limit: 40, enable_warmup: false })
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    return (
        <Modal isOpen={isOpen} onClose={onClose} title="Add Email Account">
            <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                    <label className="block text-sm text-white/60 mb-2">Email Address</label>
                    <input
                        type="email"
                        className="input-field"
                        placeholder="your@email.com"
                        value={formData.email}
                        onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                        required
                    />
                </div>

                <div className="grid grid-cols-2 gap-4">
                    <div>
                        <label className="block text-sm text-white/60 mb-2">SMTP Host</label>
                        <input
                            type="text"
                            className="input-field"
                            placeholder="smtp.gmail.com"
                            value={formData.smtp_host}
                            onChange={(e) => setFormData({ ...formData, smtp_host: e.target.value })}
                            required
                        />
                    </div>
                    <div>
                        <label className="block text-sm text-white/60 mb-2">SMTP Port</label>
                        <input
                            type="number"
                            className="input-field"
                            value={formData.smtp_port}
                            onChange={(e) => setFormData({ ...formData, smtp_port: parseInt(e.target.value) })}
                        />
                    </div>
                </div>

                <div>
                    <label className="block text-sm text-white/60 mb-2">Password / App Password</label>
                    <input
                        type="password"
                        className="input-field"
                        placeholder="••••••••"
                        value={formData.smtp_password}
                        onChange={(e) => setFormData({ ...formData, smtp_password: e.target.value })}
                        required
                    />
                </div>

                <div>
                    <label className="block text-sm text-white/60 mb-2">IMAP Host (for reply detection)</label>
                    <input
                        type="text"
                        className="input-field"
                        placeholder="imap.gmail.com"
                        value={formData.imap_host}
                        onChange={(e) => setFormData({ ...formData, imap_host: e.target.value })}
                    />
                </div>

                <div className="grid grid-cols-2 gap-4">
                    <div>
                        <label className="block text-sm text-white/60 mb-2">Daily Limit</label>
                        <input
                            type="number"
                            className="input-field"
                            value={formData.daily_limit}
                            onChange={(e) => setFormData({ ...formData, daily_limit: parseInt(e.target.value) })}
                        />
                    </div>
                    <div className="flex items-end">
                        <label className="flex items-center gap-3 cursor-pointer">
                            <input
                                type="checkbox"
                                checked={formData.enable_warmup}
                                onChange={(e) => setFormData({ ...formData, enable_warmup: e.target.checked })}
                                className="w-5 h-5 rounded border-white/20 bg-white/5"
                            />
                            <span className="text-sm">Enable Warmup</span>
                        </label>
                    </div>
                </div>

                {error && (
                    <div className="p-3 rounded-lg bg-red-500/20 border border-red-500/30 text-red-400 text-sm">
                        {error}
                    </div>
                )}

                <div className="flex gap-3 pt-4">
                    <button type="button" onClick={onClose} className="btn-secondary flex-1">
                        Cancel
                    </button>
                    <button type="submit" disabled={loading} className="btn-primary flex-1">
                        {loading ? 'Adding...' : 'Add Account'}
                    </button>
                </div>
            </form>
        </Modal>
    )
}

function AccountCard({ account, onRefresh }) {
    const [menuOpen, setMenuOpen] = useState(false)
    const [testing, setTesting] = useState(false)
    const [testResult, setTestResult] = useState(null)

    const getStatusBadge = () => {
        switch (account.status) {
            case 'active':
                return <span className="badge-success"><CheckCircle className="w-3 h-3 mr-1" /> Active</span>
            case 'warming':
                return <span className="badge-warning"><Flame className="w-3 h-3 mr-1" /> Warming</span>
            case 'paused':
                return <span className="badge-neutral"><Pause className="w-3 h-3 mr-1" /> Paused</span>
            case 'error':
                return <span className="badge-error"><XCircle className="w-3 h-3 mr-1" /> Error</span>
            default:
                return <span className="badge-neutral">{account.status}</span>
        }
    }

    const handleTest = async () => {
        setTesting(true)
        setTestResult(null)
        try {
            const result = await testAccountSmtp(account.id)
            setTestResult(result)
        } catch (err) {
            setTestResult({ success: false, error: err.message })
        } finally {
            setTesting(false)
        }
    }

    const handlePauseResume = async () => {
        if (account.status === 'paused') {
            await resumeAccount(account.id)
        } else {
            await pauseAccount(account.id)
        }
        onRefresh()
    }

    const handleDelete = async () => {
        if (confirm('Are you sure you want to delete this account?')) {
            await deleteAccount(account.id)
            onRefresh()
        }
    }

    const progressPercent = (account.sent_today / account.daily_limit) * 100

    return (
        <motion.div
            className="card group"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            whileHover={{ y: -4 }}
        >
            <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                    <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-blue-500 to-cyan-500 flex items-center justify-center">
                        <Mail className="w-6 h-6 text-white" />
                    </div>
                    <div>
                        <h3 className="font-semibold">{account.email}</h3>
                        <p className="text-sm text-white/50">{account.smtp_host}</p>
                    </div>
                </div>
                <div className="relative">
                    <button
                        onClick={() => setMenuOpen(!menuOpen)}
                        className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                    >
                        <MoreVertical className="w-5 h-5 text-white/60" />
                    </button>
                    {menuOpen && (
                        <div className="absolute right-0 top-full mt-2 w-48 glass rounded-xl py-2 z-10">
                            <button
                                onClick={handleTest}
                                className="w-full px-4 py-2 text-left text-sm hover:bg-white/10 flex items-center gap-2"
                            >
                                <TestTube className="w-4 h-4" /> Test Connection
                            </button>
                            <button
                                onClick={handlePauseResume}
                                className="w-full px-4 py-2 text-left text-sm hover:bg-white/10 flex items-center gap-2"
                            >
                                {account.status === 'paused' ? <Play className="w-4 h-4" /> : <Pause className="w-4 h-4" />}
                                {account.status === 'paused' ? 'Resume' : 'Pause'}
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
                {account.warmup_enabled && (
                    <span className="badge-info">Day {account.warmup_day}</span>
                )}
            </div>

            <div className="mb-2">
                <div className="flex justify-between text-sm mb-1">
                    <span className="text-white/60">Sent today</span>
                    <span>{account.sent_today} / {account.daily_limit}</span>
                </div>
                <div className="progress-bar">
                    <div className="progress-bar-fill" style={{ width: `${progressPercent}%` }} />
                </div>
            </div>

            {testing && (
                <div className="mt-4 p-3 rounded-lg bg-white/5 text-sm text-white/60">
                    Testing connection...
                </div>
            )}

            {testResult && (
                <div className={`mt-4 p-3 rounded-lg text-sm ${testResult.success ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}`}>
                    {testResult.success ? '✓ Connection successful' : `✗ ${testResult.error}`}
                </div>
            )}

            {account.last_error && account.status === 'error' && (
                <div className="mt-4 p-3 rounded-lg bg-red-500/20 text-red-400 text-sm">
                    {account.last_error}
                </div>
            )}
        </motion.div>
    )
}

export default function Accounts() {
    const [accounts, setAccounts] = useState([])
    const [loading, setLoading] = useState(true)
    const [showAddModal, setShowAddModal] = useState(false)

    const fetchAccounts = async () => {
        try {
            const data = await getAccounts()
            setAccounts(data)
        } catch (err) {
            console.error(err)
        } finally {
            setLoading(false)
        }
    }

    useEffect(() => {
        fetchAccounts()
    }, [])

    return (
        <div className="space-y-8">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-bold mb-2">Email Accounts</h1>
                    <p className="text-white/50">Manage your sending accounts and monitor their health.</p>
                </div>
                <button onClick={() => setShowAddModal(true)} className="btn-primary flex items-center gap-2">
                    <Plus className="w-4 h-4" />
                    Add Account
                </button>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="glass rounded-xl p-4">
                    <p className="text-sm text-white/50 mb-1">Total Accounts</p>
                    <p className="text-2xl font-bold">{accounts.length}</p>
                </div>
                <div className="glass rounded-xl p-4">
                    <p className="text-sm text-white/50 mb-1">Active</p>
                    <p className="text-2xl font-bold text-green-400">
                        {accounts.filter(a => a.status === 'active').length}
                    </p>
                </div>
                <div className="glass rounded-xl p-4">
                    <p className="text-sm text-white/50 mb-1">Warming Up</p>
                    <p className="text-2xl font-bold text-yellow-400">
                        {accounts.filter(a => a.status === 'warming').length}
                    </p>
                </div>
                <div className="glass rounded-xl p-4">
                    <p className="text-sm text-white/50 mb-1">Sent Today</p>
                    <p className="text-2xl font-bold text-blue-400">
                        {accounts.reduce((sum, a) => sum + a.sent_today, 0)}
                    </p>
                </div>
            </div>

            {/* Accounts Grid */}
            {loading ? (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {[1, 2, 3].map(i => (
                        <div key={i} className="card animate-pulse">
                            <div className="h-48 bg-white/5 rounded-xl" />
                        </div>
                    ))}
                </div>
            ) : accounts.length === 0 ? (
                <div className="card text-center py-16">
                    <Mail className="w-16 h-16 text-white/20 mx-auto mb-4" />
                    <h3 className="text-xl font-semibold mb-2">No accounts yet</h3>
                    <p className="text-white/50 mb-6">Add your first email account to start sending.</p>
                    <button onClick={() => setShowAddModal(true)} className="btn-primary">
                        Add Your First Account
                    </button>
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {accounts.map(account => (
                        <AccountCard key={account.id} account={account} onRefresh={fetchAccounts} />
                    ))}
                </div>
            )}

            <AddAccountModal
                isOpen={showAddModal}
                onClose={() => setShowAddModal(false)}
                onSuccess={fetchAccounts}
            />
        </div>
    )
}
