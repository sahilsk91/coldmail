import { Outlet, NavLink, useLocation } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
    LayoutDashboard,
    Mail,
    Users,
    Megaphone,
    BarChart3,
    MessageSquare,
    Flame,
    Zap,
    ChevronRight
} from 'lucide-react'

const navigation = [
    { name: 'Dashboard', href: '/', icon: LayoutDashboard },
    { name: 'Inbox', href: '/inbox', icon: MessageSquare },
    { name: 'Warmup', href: '/warmup', icon: Flame },
    { name: 'Accounts', href: '/accounts', icon: Mail },
    { name: 'Campaigns', href: '/campaigns', icon: Megaphone },
    { name: 'Contacts', href: '/contacts', icon: Users },
    { name: 'Analytics', href: '/analytics', icon: BarChart3 },
]

function Sidebar() {
    const location = useLocation()

    return (
        <aside className="fixed left-0 top-0 bottom-0 w-64 bg-dark-950/80 backdrop-blur-xl border-r border-white/5 z-50">
            {/* Logo */}
            <div className="h-16 flex items-center gap-3 px-6 border-b border-white/5">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-purple-500 flex items-center justify-center">
                    <Zap className="w-5 h-5 text-white" />
                </div>
                <div>
                    <h1 className="font-bold text-lg">ColdMail</h1>
                    <p className="text-xs text-white/40">Cold Email Outreach</p>
                </div>
            </div>

            {/* Navigation */}
            <nav className="p-4 space-y-1">
                {navigation.map((item) => {
                    const isActive = location.pathname === item.href ||
                        (item.href !== '/' && location.pathname.startsWith(item.href))

                    return (
                        <NavLink
                            key={item.name}
                            to={item.href}
                            className={`sidebar-item ${isActive ? 'active' : ''}`}
                        >
                            <item.icon className="w-5 h-5" />
                            <span className="font-medium">{item.name}</span>
                            {isActive && (
                                <ChevronRight className="w-4 h-4 ml-auto" />
                            )}
                        </NavLink>
                    )
                })}
            </nav>

            {/* Bottom section */}
            <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-white/5">
                <div className="glass rounded-xl p-4">
                    <div className="flex items-center gap-3 mb-3">
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-green-500 to-emerald-500 flex items-center justify-center">
                            <Zap className="w-4 h-4" />
                        </div>
                        <div>
                            <p className="text-sm font-medium">Pro Features</p>
                            <p className="text-xs text-white/40">Unlimited sending</p>
                        </div>
                    </div>
                    <div className="progress-bar">
                        <div className="progress-bar-fill" style={{ width: '75%' }} />
                    </div>
                    <p className="text-xs text-white/40 mt-2">750/1000 emails today</p>
                </div>
            </div>
        </aside>
    )
}

function Header() {
    return (
        <header className="h-16 border-b border-white/5 flex items-center justify-between px-8 bg-dark-950/50 backdrop-blur-xl sticky top-0 z-40">
            <div className="flex items-center gap-4">
                <div className="relative">
                    <input
                        type="text"
                        placeholder="Search campaigns, contacts..."
                        className="w-80 pl-10 pr-4 py-2 rounded-xl bg-white/5 border border-white/10 text-sm placeholder-white/40 focus:outline-none focus:border-primary-500/50 transition-colors"
                    />
                    <svg className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-white/40" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                    </svg>
                </div>
            </div>

            <div className="flex items-center gap-4">
                <button className="relative p-2 rounded-lg hover:bg-white/5 transition-colors">
                    <svg className="w-5 h-5 text-white/60" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
                    </svg>
                    <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full" />
                </button>

                <div className="flex items-center gap-3 pl-4 border-l border-white/10">
                    <div className="w-9 h-9 rounded-full bg-gradient-to-br from-primary-500 to-purple-500 flex items-center justify-center font-semibold text-sm">
                        SA
                    </div>
                </div>
            </div>
        </header>
    )
}

export default function Layout() {
    return (
        <div className="min-h-screen bg-dark-950">
            {/* Background gradient */}
            <div className="fixed inset-0 pointer-events-none">
                <div className="absolute top-0 right-0 w-[800px] h-[800px] bg-primary-500/10 rounded-full blur-[150px] -translate-y-1/2 translate-x-1/2" />
                <div className="absolute bottom-0 left-0 w-[600px] h-[600px] bg-purple-500/10 rounded-full blur-[150px] translate-y-1/2 -translate-x-1/2" />
            </div>

            <Sidebar />

            <main className="ml-64">
                <Header />
                <motion.div
                    className="p-8"
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3 }}
                >
                    <Outlet />
                </motion.div>
            </main>
        </div>
    )
}
