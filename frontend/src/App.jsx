import { useState } from 'react'
import { MessageSquare, LayoutDashboard, Zap } from 'lucide-react'
import ChatPage from './pages/ChatPage.jsx'
import AdminPage from './pages/AdminPage.jsx'

const TABS = [
  { id: 'chat',  label: 'Customer Chat',     Icon: MessageSquare },
  { id: 'admin', label: 'Admin Dashboard',   Icon: LayoutDashboard },
]

export default function App() {
  const [tab, setTab] = useState('chat')

  return (
    <div className="min-h-screen bg-surface-900 flex flex-col font-sans">
      {/* Header */}
      <header className="border-b border-white/10 bg-surface-800/80 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-indigo-600 flex items-center justify-center">
              <Zap size={16} className="text-white" />
            </div>
            <span className="font-semibold text-white tracking-tight">
              ARIA <span className="text-slate-400 font-normal text-sm">by ACME Store</span>
            </span>
          </div>

          <nav className="flex gap-1">
            {TABS.map(({ id, label, Icon }) => (
              <button
                key={id}
                onClick={() => setTab(id)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                  tab === id
                    ? 'bg-indigo-600 text-white'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-white/5'
                }`}
              >
                <Icon size={14} />
                {label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      {/* Content */}
      <main className="flex-1 flex flex-col">
        {tab === 'chat'  && <ChatPage />}
        {tab === 'admin' && <AdminPage />}
      </main>
    </div>
  )
}
