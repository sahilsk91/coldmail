import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Inbox from './pages/Inbox'
import Accounts from './pages/Accounts'
import Campaigns from './pages/Campaigns'
import CampaignDetail from './pages/CampaignDetail'
import Contacts from './pages/Contacts'
import Analytics from './pages/Analytics'
import Warmup from './pages/Warmup'

function App() {
    return (
        <Routes>
            <Route path="/" element={<Layout />}>
                <Route index element={<Dashboard />} />
                <Route path="inbox" element={<Inbox />} />
                <Route path="accounts" element={<Accounts />} />
                <Route path="campaigns" element={<Campaigns />} />
                <Route path="campaigns/:id" element={<CampaignDetail />} />
                <Route path="contacts" element={<Contacts />} />
                <Route path="analytics" element={<Analytics />} />
                <Route path="warmup" element={<Warmup />} />
            </Route>
        </Routes>
    )
}

export default App

