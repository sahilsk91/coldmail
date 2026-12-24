import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { Plus, Users, Mail, Search, Trash2, Ban, X } from 'lucide-react'
import { getContacts, createContact, deleteContact, unsubscribeContact } from '../api'

function Modal({ isOpen, onClose, title, children }) {
    if (!isOpen) return null
    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
            <div className="relative w-full max-w-lg card">
                <div className="flex items-center justify-between mb-6">
                    <h2 className="text-xl font-semibold">{title}</h2>
                    <button onClick={onClose} className="p-2 hover:bg-white/10 rounded-lg"><X className="w-5 h-5" /></button>
                </div>
                {children}
            </div>
        </div>
    )
}

export default function Contacts() {
    const [contacts, setContacts] = useState([])
    const [loading, setLoading] = useState(true)
    const [search, setSearch] = useState('')
    const [showAdd, setShowAdd] = useState(false)
    const [form, setForm] = useState({ email: '', first_name: '', last_name: '', company_name: '', phone: '' })

    const fetchContacts = async () => {
        try {
            const data = await getContacts(search)
            setContacts(data)
        } catch (err) { console.error(err) }
        finally { setLoading(false) }
    }

    useEffect(() => { fetchContacts() }, [search])

    const handleAdd = async (e) => {
        e.preventDefault()
        await createContact(form)
        setShowAdd(false)
        setForm({ email: '', first_name: '', last_name: '', company_name: '', phone: '' })
        fetchContacts()
    }

    const handleDelete = async (id) => {
        if (confirm('Delete this contact?')) {
            await deleteContact(id)
            fetchContacts()
        }
    }

    const handleUnsubscribe = async (id) => {
        await unsubscribeContact(id)
        fetchContacts()
    }

    return (
        <div className="space-y-8">
            <div className="flex items-center justify-between">
                <div><h1 className="text-3xl font-bold mb-2">Contacts</h1><p className="text-white/50">Manage your contact database.</p></div>
                <button onClick={() => setShowAdd(true)} className="btn-primary flex items-center gap-2"><Plus className="w-4 h-4" />Add Contact</button>
            </div>

            <div className="flex gap-4">
                <div className="relative flex-1">
                    <Search className="w-5 h-5 absolute left-3 top-1/2 -translate-y-1/2 text-white/40" />
                    <input className="input-field pl-10" placeholder="Search contacts..." value={search} onChange={e => setSearch(e.target.value)} />
                </div>
            </div>

            <div className="grid grid-cols-4 gap-4">
                <div className="glass rounded-xl p-4"><p className="text-sm text-white/50 mb-1">Total</p><p className="text-2xl font-bold">{contacts.length}</p></div>
                <div className="glass rounded-xl p-4"><p className="text-sm text-white/50 mb-1">Active</p><p className="text-2xl font-bold text-green-400">{contacts.filter(c => !c.unsubscribed).length}</p></div>
                <div className="glass rounded-xl p-4"><p className="text-sm text-white/50 mb-1">Unsubscribed</p><p className="text-2xl font-bold text-red-400">{contacts.filter(c => c.unsubscribed).length}</p></div>
                <div className="glass rounded-xl p-4"><p className="text-sm text-white/50 mb-1">With Phone</p><p className="text-2xl font-bold text-blue-400">{contacts.filter(c => c.phone).length}</p></div>
            </div>

            <div className="card overflow-hidden">
                <table className="w-full">
                    <thead><tr className="border-b border-white/10">
                        <th className="text-left text-sm text-white/50 font-medium p-4">Email</th>
                        <th className="text-left text-sm text-white/50 font-medium p-4">Name</th>
                        <th className="text-left text-sm text-white/50 font-medium p-4">Company</th>
                        <th className="text-left text-sm text-white/50 font-medium p-4">Status</th>
                        <th className="text-right text-sm text-white/50 font-medium p-4">Actions</th>
                    </tr></thead>
                    <tbody>
                        {loading ? (
                            <tr><td colSpan={5} className="p-8 text-center text-white/50">Loading...</td></tr>
                        ) : contacts.length === 0 ? (
                            <tr><td colSpan={5} className="p-8 text-center"><Users className="w-12 h-12 text-white/20 mx-auto mb-4" /><p className="text-white/50">No contacts found</p></td></tr>
                        ) : contacts.map(c => (
                            <tr key={c.id} className="table-row">
                                <td className="p-4"><div className="flex items-center gap-3"><div className="w-10 h-10 rounded-full bg-primary-500/20 flex items-center justify-center text-primary-400 font-medium">{c.email[0].toUpperCase()}</div><span>{c.email}</span></div></td>
                                <td className="p-4 text-white/70">{c.first_name} {c.last_name}</td>
                                <td className="p-4 text-white/70">{c.company_name || '-'}</td>
                                <td className="p-4">{c.unsubscribed ? <span className="badge-error">Unsubscribed</span> : <span className="badge-success">Active</span>}</td>
                                <td className="p-4 text-right">
                                    <button onClick={() => handleUnsubscribe(c.id)} className="p-2 hover:bg-white/10 rounded-lg text-white/40 hover:text-yellow-400" title="Unsubscribe"><Ban className="w-4 h-4" /></button>
                                    <button onClick={() => handleDelete(c.id)} className="p-2 hover:bg-white/10 rounded-lg text-white/40 hover:text-red-400" title="Delete"><Trash2 className="w-4 h-4" /></button>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            <Modal isOpen={showAdd} onClose={() => setShowAdd(false)} title="Add Contact">
                <form onSubmit={handleAdd} className="space-y-4">
                    <div><label className="block text-sm text-white/60 mb-2">Email</label><input className="input-field" type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} required /></div>
                    <div className="grid grid-cols-2 gap-4">
                        <div><label className="block text-sm text-white/60 mb-2">First Name</label><input className="input-field" value={form.first_name} onChange={e => setForm({ ...form, first_name: e.target.value })} /></div>
                        <div><label className="block text-sm text-white/60 mb-2">Last Name</label><input className="input-field" value={form.last_name} onChange={e => setForm({ ...form, last_name: e.target.value })} /></div>
                    </div>
                    <div><label className="block text-sm text-white/60 mb-2">Company</label><input className="input-field" value={form.company_name} onChange={e => setForm({ ...form, company_name: e.target.value })} /></div>
                    <div className="flex gap-3 pt-4"><button type="button" onClick={() => setShowAdd(false)} className="btn-secondary flex-1">Cancel</button><button type="submit" className="btn-primary flex-1">Add Contact</button></div>
                </form>
            </Modal>
        </div>
    )
}
