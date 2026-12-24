import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowLeft, Plus, Play, Pause, Mail, Eye, MousePointerClick, MessageSquare, Clock, Trash2, Upload, X, GripVertical } from 'lucide-react'
import { getCampaign, getCampaignStats, startCampaign, pauseCampaign, addStep, deleteStep, importContacts } from '../api'

function Modal({ isOpen, onClose, title, children }) {
    if (!isOpen) return null
    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
            <div className="relative w-full max-w-2xl card max-h-[90vh] overflow-y-auto">
                <div className="flex items-center justify-between mb-6">
                    <h2 className="text-xl font-semibold">{title}</h2>
                    <button onClick={onClose} className="p-2 hover:bg-white/10 rounded-lg"><X className="w-5 h-5" /></button>
                </div>
                {children}
            </div>
        </div>
    )
}

function SequenceStep({ step, onDelete }) {
    return (
        <motion.div className="glass rounded-xl p-4 flex gap-4" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <div className="flex items-center text-white/30"><GripVertical className="w-5 h-5" /></div>
            <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-primary-500 to-purple-500 flex items-center justify-center font-bold shrink-0">{step.step_order}</div>
            <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                    <h4 className="font-medium truncate">{step.subject}</h4>
                    {step.delay_days > 0 && <span className="badge-neutral flex items-center gap-1"><Clock className="w-3 h-3" />+{step.delay_days}d</span>}
                </div>
                <p className="text-sm text-white/50 line-clamp-2">{step.body}</p>
            </div>
            <button onClick={() => onDelete(step.id)} className="p-2 hover:bg-red-500/20 rounded-lg text-white/40 hover:text-red-400"><Trash2 className="w-4 h-4" /></button>
        </motion.div>
    )
}

export default function CampaignDetail() {
    const { id } = useParams()
    const navigate = useNavigate()
    const [campaign, setCampaign] = useState(null)
    const [stats, setStats] = useState(null)
    const [loading, setLoading] = useState(true)
    const [showAddStep, setShowAddStep] = useState(false)
    const [showImport, setShowImport] = useState(false)
    const [stepForm, setStepForm] = useState({ step_order: 1, delay_days: 0, subject: '', body: '' })
    const [importFile, setImportFile] = useState(null)

    const fetchCampaign = async () => {
        try {
            const [c, s] = await Promise.all([getCampaign(id), getCampaignStats(id)])
            setCampaign(c); setStats(s)
        } catch (err) { console.error(err) } finally { setLoading(false) }
    }

    useEffect(() => { fetchCampaign() }, [id])

    const handleStartPause = async () => {
        campaign.status === 'active' ? await pauseCampaign(id) : await startCampaign(id)
        fetchCampaign()
    }

    const handleAddStep = async (e) => {
        e.preventDefault()
        await addStep(id, stepForm)
        setShowAddStep(false)
        setStepForm({ step_order: (campaign.steps?.length || 0) + 2, delay_days: 3, subject: '', body: '' })
        fetchCampaign()
    }

    const handleImport = async (e) => {
        e.preventDefault()
        if (!importFile) return
        await importContacts(id, importFile, { email_col: 'email', first_name_col: 'first_name', company_col: 'company_name' })
        setShowImport(false)
        fetchCampaign()
    }

    if (loading) return <div className="animate-pulse"><div className="h-48 bg-white/5 rounded-xl" /></div>
    if (!campaign) return <div>Campaign not found</div>

    return (
        <div className="space-y-8">
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-4">
                    <button onClick={() => navigate('/campaigns')} className="p-2 hover:bg-white/10 rounded-lg"><ArrowLeft className="w-5 h-5" /></button>
                    <div><h1 className="text-3xl font-bold mb-1">{campaign.name}</h1><p className="text-white/50">{campaign.description || 'No description'}</p></div>
                </div>
                <div className="flex gap-3">
                    <button onClick={() => setShowImport(true)} className="btn-secondary flex items-center gap-2"><Upload className="w-4 h-4" />Import</button>
                    <button onClick={handleStartPause} className="btn-primary flex items-center gap-2">
                        {campaign.status === 'active' ? <><Pause className="w-4 h-4" />Pause</> : <><Play className="w-4 h-4" />Start</>}
                    </button>
                </div>
            </div>

            <div className="grid grid-cols-4 gap-4">
                {[{ icon: Mail, label: 'Sent', value: stats?.emails?.sent || 0, color: 'blue' },
                { icon: Eye, label: 'Open Rate', value: `${stats?.rates?.open_rate || 0}%`, color: 'green' },
                { icon: MousePointerClick, label: 'Click Rate', value: `${stats?.rates?.click_rate || 0}%`, color: 'orange' },
                { icon: MessageSquare, label: 'Reply Rate', value: `${stats?.rates?.reply_rate || 0}%`, color: 'purple' }
                ].map(s => (
                    <div key={s.label} className="stat-card">
                        <div className="flex items-center gap-3"><div className={`w-10 h-10 rounded-lg bg-${s.color}-500/20 flex items-center justify-center`}><s.icon className={`w-5 h-5 text-${s.color}-400`} /></div>
                            <div><p className="text-2xl font-bold">{s.value}</p><p className="text-sm text-white/50">{s.label}</p></div></div>
                    </div>
                ))}
            </div>

            <div className="card">
                <div className="flex items-center justify-between mb-6">
                    <div><h3 className="text-lg font-semibold mb-1">Email Sequence</h3><p className="text-sm text-white/50">Build your follow-up sequence</p></div>
                    <button onClick={() => { setStepForm({ step_order: (campaign.steps?.length || 0) + 1, delay_days: campaign.steps?.length ? 3 : 0, subject: '', body: '' }); setShowAddStep(true) }} className="btn-secondary flex items-center gap-2"><Plus className="w-4 h-4" />Add Step</button>
                </div>
                {campaign.steps?.length ? (
                    <div className="space-y-3">{campaign.steps.map(s => <SequenceStep key={s.id} step={s} onDelete={async (sid) => { await deleteStep(sid); fetchCampaign() }} />)}</div>
                ) : (
                    <div className="text-center py-12"><Mail className="w-12 h-12 text-white/20 mx-auto mb-4" /><p className="text-white/50">Add your first email step</p></div>
                )}
            </div>

            <Modal isOpen={showAddStep} onClose={() => setShowAddStep(false)} title={`Add Step ${stepForm.step_order}`}>
                <form onSubmit={handleAddStep} className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                        <div><label className="block text-sm text-white/60 mb-2">Step #</label><input type="number" className="input-field" value={stepForm.step_order} onChange={e => setStepForm({ ...stepForm, step_order: +e.target.value })} /></div>
                        <div><label className="block text-sm text-white/60 mb-2">Wait Days</label><input type="number" className="input-field" value={stepForm.delay_days} onChange={e => setStepForm({ ...stepForm, delay_days: +e.target.value })} /></div>
                    </div>
                    <div><label className="block text-sm text-white/60 mb-2">Subject</label><input className="input-field" placeholder="Hi {{first_name}}" value={stepForm.subject} onChange={e => setStepForm({ ...stepForm, subject: e.target.value })} required /></div>
                    <div><label className="block text-sm text-white/60 mb-2">Body</label><textarea className="input-field min-h-[150px]" value={stepForm.body} onChange={e => setStepForm({ ...stepForm, body: e.target.value })} required /></div>
                    <div className="flex gap-3 pt-4"><button type="button" onClick={() => setShowAddStep(false)} className="btn-secondary flex-1">Cancel</button><button type="submit" className="btn-primary flex-1">Add Step</button></div>
                </form>
            </Modal>

            <Modal isOpen={showImport} onClose={() => setShowImport(false)} title="Import Contacts">
                <form onSubmit={handleImport} className="space-y-4">
                    <div className="border-2 border-dashed border-white/20 rounded-xl p-8 text-center cursor-pointer" onClick={() => document.getElementById('csv').click()}>
                        <Upload className="w-12 h-12 text-white/30 mx-auto mb-4" />
                        <p className="text-white/60">{importFile ? importFile.name : 'Click to upload CSV'}</p>
                        <input id="csv" type="file" accept=".csv" className="hidden" onChange={e => setImportFile(e.target.files[0])} />
                    </div>
                    <div className="flex gap-3"><button type="button" onClick={() => setShowImport(false)} className="btn-secondary flex-1">Cancel</button><button type="submit" disabled={!importFile} className="btn-primary flex-1">Import</button></div>
                </form>
            </Modal>
        </div>
    )
}
