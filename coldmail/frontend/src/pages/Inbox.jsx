import { useState, useEffect, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Search, Send, Paperclip, MoreVertical, Check, CheckCheck, ArrowLeft, Mail, MessageSquare, Loader2 } from 'lucide-react'

const API_BASE = '/api'

function ConversationList({ conversations, selected, onSelect, searchQuery, onSearchChange, loading }) {
    const filtered = conversations.filter(c =>
        c.contact.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        c.contact.email.toLowerCase().includes(searchQuery.toLowerCase()) ||
        c.contact.company.toLowerCase().includes(searchQuery.toLowerCase())
    )

    return (
        <div className="w-80 border-r border-white/5 flex flex-col h-full">
            {/* Search */}
            <div className="p-4 border-b border-white/5">
                <div className="relative">
                    <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-white/40" />
                    <input
                        className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-white/5 border border-white/10 text-sm placeholder-white/40 focus:outline-none focus:border-primary-500/50"
                        placeholder="Search conversations..."
                        value={searchQuery}
                        onChange={(e) => onSearchChange(e.target.value)}
                    />
                </div>
            </div>

            {/* Conversation list */}
            <div className="flex-1 overflow-y-auto">
                {loading ? (
                    <div className="flex items-center justify-center h-32">
                        <Loader2 className="w-6 h-6 animate-spin text-primary-500" />
                    </div>
                ) : filtered.length === 0 ? (
                    <div className="flex flex-col items-center justify-center h-32 text-white/40">
                        <Mail className="w-8 h-8 mb-2" />
                        <p>No conversations yet</p>
                    </div>
                ) : (
                    filtered.map(conv => (
                        <motion.div
                            key={conv.id}
                            className={`p-4 cursor-pointer transition-colors border-b border-white/5 ${selected?.id === conv.id ? 'bg-primary-500/10' : 'hover:bg-white/5'}`}
                            onClick={() => onSelect(conv)}
                            whileHover={{ x: 4 }}
                        >
                            <div className="flex items-start gap-3">
                                <div className="w-12 h-12 rounded-full bg-gradient-to-br from-primary-500 to-purple-500 flex items-center justify-center font-semibold text-sm shrink-0">
                                    {conv.contact.name.split(' ').map(n => n[0]).join('').slice(0, 2)}
                                </div>
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center justify-between mb-1">
                                        <h4 className="font-medium truncate">{conv.contact.name}</h4>
                                        <span className={`text-xs ${conv.unread ? 'text-primary-400' : 'text-white/40'}`}>{conv.lastTime}</span>
                                    </div>
                                    <p className="text-sm text-white/50 truncate">{conv.contact.company || conv.contact.email}</p>
                                    <div className="flex items-center gap-2 mt-1">
                                        <p className="text-sm text-white/60 truncate flex-1">{conv.lastMessage}</p>
                                        {conv.unread > 0 && (
                                            <span className="w-5 h-5 rounded-full bg-primary-500 text-xs flex items-center justify-center font-medium">
                                                {conv.unread}
                                            </span>
                                        )}
                                    </div>
                                </div>
                            </div>
                        </motion.div>
                    ))
                )}
            </div>
        </div>
    )
}

function MessageBubble({ message, isLast }) {
    const isSent = message.type === 'sent'

    return (
        <motion.div
            className={`flex ${isSent ? 'justify-end' : 'justify-start'} mb-3`}
            initial={{ opacity: 0, y: 20, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={{ duration: 0.2 }}
        >
            <div className={`max-w-[70%] ${isSent ? 'order-2' : ''}`}>
                {message.subject && isSent && (
                    <p className="text-xs text-white/40 mb-1 text-right">Subject: {message.subject}</p>
                )}
                <div
                    className={`rounded-2xl px-4 py-3 ${isSent
                        ? 'bg-gradient-to-br from-primary-500 to-primary-600 rounded-br-md'
                        : 'bg-white/10 rounded-bl-md'
                        }`}
                >
                    <p className="text-sm whitespace-pre-wrap leading-relaxed">{message.body}</p>
                    <div className={`flex items-center gap-1 mt-2 ${isSent ? 'justify-end' : ''}`}>
                        <span className="text-xs text-white/50">{message.time}</span>
                        {isSent && (
                            <span className="text-white/60">
                                {message.status === 'read' ? (
                                    <CheckCheck className="w-4 h-4 text-blue-400" />
                                ) : message.status === 'delivered' ? (
                                    <CheckCheck className="w-4 h-4" />
                                ) : (
                                    <Check className="w-4 h-4" />
                                )}
                            </span>
                        )}
                    </div>
                </div>
            </div>
        </motion.div>
    )
}

function ChatView({ conversation, onBack, onSendMessage }) {
    const [message, setMessage] = useState('')
    const messagesEndRef = useRef(null)

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, [conversation?.messages])

    const handleSend = () => {
        if (!message.trim()) return
        onSendMessage(message)
        setMessage('')
    }

    const handleKeyPress = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSend()
        }
    }

    if (!conversation) {
        return (
            <div className="flex-1 flex items-center justify-center">
                <div className="text-center">
                    <MessageSquare className="w-16 h-16 text-white/20 mx-auto mb-4" />
                    <h3 className="text-xl font-medium mb-2">Select a conversation</h3>
                    <p className="text-white/50">Choose a contact to view the email thread</p>
                </div>
            </div>
        )
    }

    return (
        <div className="flex-1 flex flex-col h-full">
            {/* Chat Header */}
            <div className="h-16 px-6 border-b border-white/5 flex items-center justify-between bg-dark-900/50 backdrop-blur-xl">
                <div className="flex items-center gap-4">
                    <button onClick={onBack} className="lg:hidden p-2 hover:bg-white/10 rounded-lg">
                        <ArrowLeft className="w-5 h-5" />
                    </button>
                    <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary-500 to-purple-500 flex items-center justify-center font-semibold text-sm">
                        {conversation.contact.name.split(' ').map(n => n[0]).join('')}
                    </div>
                    <div>
                        <h3 className="font-semibold">{conversation.contact.name}</h3>
                        <p className="text-sm text-white/50">{conversation.contact.email} • {conversation.campaign}</p>
                    </div>
                </div>
                <button className="p-2 hover:bg-white/10 rounded-lg">
                    <MoreVertical className="w-5 h-5 text-white/60" />
                </button>
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-6 space-y-1" style={{ backgroundImage: 'url("data:image/svg+xml,%3Csvg width="60" height="60" viewBox="0 0 60 60" xmlns="http://www.w3.org/2000/svg"%3E%3Cg fill="none" fill-rule="evenodd"%3E%3Cg fill="%239C92AC" fill-opacity="0.03"%3E%3Cpath d="M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z"/%3E%3C/g%3E%3C/g%3E%3C/svg%3E")' }}>
                <AnimatePresence>
                    {conversation.messages.map((msg, idx) => (
                        <MessageBubble
                            key={msg.id}
                            message={msg}
                            isLast={idx === conversation.messages.length - 1}
                        />
                    ))}
                </AnimatePresence>
                <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <div className="p-4 border-t border-white/5 bg-dark-900/50 backdrop-blur-xl">
                <div className="flex items-end gap-3">
                    <button className="p-3 hover:bg-white/10 rounded-xl transition-colors">
                        <Paperclip className="w-5 h-5 text-white/60" />
                    </button>
                    <div className="flex-1 relative">
                        <textarea
                            className="w-full px-4 py-3 rounded-2xl bg-white/5 border border-white/10 text-sm placeholder-white/40 focus:outline-none focus:border-primary-500/50 resize-none max-h-32"
                            placeholder="Type a message..."
                            rows={1}
                            value={message}
                            onChange={(e) => setMessage(e.target.value)}
                            onKeyPress={handleKeyPress}
                            style={{ minHeight: '48px' }}
                        />
                    </div>
                    <button
                        onClick={handleSend}
                        disabled={!message.trim()}
                        className={`p-3 rounded-xl transition-all ${message.trim() ? 'bg-primary-500 hover:bg-primary-600' : 'bg-white/10 cursor-not-allowed'}`}
                    >
                        <Send className="w-5 h-5" />
                    </button>
                </div>
                <p className="text-xs text-white/30 mt-2 text-center">Press Enter to send • Shift+Enter for new line</p>
            </div>
        </div>
    )
}

export default function Inbox() {
    const [conversations, setConversations] = useState([])
    const [selected, setSelected] = useState(null)
    const [searchQuery, setSearchQuery] = useState('')
    const [mobileView, setMobileView] = useState('list') // 'list' | 'chat'
    const [loading, setLoading] = useState(true)
    const [sending, setSending] = useState(false)

    // Fetch conversations on mount
    useEffect(() => {
        fetchConversations()
    }, [])

    const fetchConversations = async () => {
        setLoading(true)
        try {
            const res = await fetch(`${API_BASE}/inbox/conversations?include_messages=true`)
            if (res.ok) {
                const data = await res.json()
                setConversations(data)
            }
        } catch (err) {
            console.error('Failed to fetch conversations:', err)
        }
        setLoading(false)
    }

    const handleSelectConversation = async (conv) => {
        // Fetch full conversation details with messages
        try {
            const res = await fetch(`${API_BASE}/inbox/conversations/${conv.id}`)
            if (res.ok) {
                const fullConv = await res.json()
                setSelected(fullConv)
                setMobileView('chat')
            }
        } catch (err) {
            console.error('Failed to fetch conversation:', err)
            setSelected(conv)
            setMobileView('chat')
        }
    }

    const handleSendMessage = async (text) => {
        if (!selected || sending) return

        setSending(true)
        try {
            const res = await fetch(`${API_BASE}/inbox/conversations/${selected.id}/reply`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ body: text })
            })

            if (res.ok) {
                // Add message to UI immediately
                const newMessage = {
                    id: Date.now(),
                    type: 'sent',
                    subject: `Re: ${selected.messages[0]?.subject || 'No subject'}`,
                    body: text,
                    time: new Date().toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }),
                    status: 'sent'
                }

                setSelected(prev => prev ? { ...prev, messages: [...prev.messages, newMessage] } : null)
                setConversations(prev => prev.map(conv =>
                    conv.id === selected.id
                        ? { ...conv, lastMessage: text, lastTime: 'Just now' }
                        : conv
                ))
            }
        } catch (err) {
            console.error('Failed to send reply:', err)
        }
        setSending(false)
    }

    return (
        <div className="space-y-6">
            <div>
                <h1 className="text-3xl font-bold mb-2">Inbox</h1>
                <p className="text-white/50">View and reply to your email conversations</p>
            </div>

            <div className="card p-0 overflow-hidden" style={{ height: 'calc(100vh - 220px)' }}>
                <div className="flex h-full">
                    {/* Desktop: always show list. Mobile: toggle */}
                    <div className={`${mobileView === 'list' ? 'block' : 'hidden'} lg:block`}>
                        <ConversationList
                            conversations={conversations}
                            selected={selected}
                            onSelect={handleSelectConversation}
                            searchQuery={searchQuery}
                            onSearchChange={setSearchQuery}
                            loading={loading}
                        />
                    </div>

                    <div className={`flex-1 ${mobileView === 'chat' ? 'block' : 'hidden'} lg:block`}>
                        <ChatView
                            conversation={selected}
                            onBack={() => setMobileView('list')}
                            onSendMessage={handleSendMessage}
                        />
                    </div>
                </div>
            </div>
        </div>
    )
}
