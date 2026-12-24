const API_BASE = '/api';

async function request(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;
    const config = {
        headers: {
            'Content-Type': 'application/json',
            ...options.headers,
        },
        ...options,
    };

    const response = await fetch(url, config);

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Request failed' }));
        throw new Error(error.detail || 'Request failed');
    }

    if (response.status === 204) {
        return null;
    }

    return response.json();
}

// Dashboard
export const getDashboard = () => request('/dashboard');

// Accounts
export const getAccounts = () => request('/accounts');
export const getAccountStats = () => request('/accounts/stats');
export const createAccount = (data) => request('/accounts', { method: 'POST', body: JSON.stringify(data) });
export const deleteAccount = (id) => request(`/accounts/${id}`, { method: 'DELETE' });
export const testAccountSmtp = (id) => request(`/accounts/${id}/test-smtp`, { method: 'POST' });
export const pauseAccount = (id) => request(`/accounts/${id}/pause`, { method: 'POST' });
export const resumeAccount = (id) => request(`/accounts/${id}/resume`, { method: 'POST' });

// Campaigns
export const getCampaigns = () => request('/campaigns');
export const getCampaign = (id) => request(`/campaigns/${id}`);
export const createCampaign = (data) => request('/campaigns', { method: 'POST', body: JSON.stringify(data) });
export const updateCampaign = (id, data) => request(`/campaigns/${id}`, { method: 'PATCH', body: JSON.stringify(data) });
export const deleteCampaign = (id) => request(`/campaigns/${id}`, { method: 'DELETE' });
export const getCampaignStats = (id) => request(`/campaigns/${id}/stats`);
export const startCampaign = (id) => request(`/campaigns/${id}/start`, { method: 'POST' });
export const pauseCampaign = (id) => request(`/campaigns/${id}/pause`, { method: 'POST' });

// Sequence Steps
export const addStep = (campaignId, data) => request(`/campaigns/${campaignId}/steps`, { method: 'POST', body: JSON.stringify(data) });
export const updateStep = (stepId, data) => request(`/campaigns/steps/${stepId}`, { method: 'PATCH', body: JSON.stringify(data) });
export const deleteStep = (stepId) => request(`/campaigns/steps/${stepId}`, { method: 'DELETE' });

// Contacts
export const getContacts = (search = '') => request(`/contacts${search ? `?search=${search}` : ''}`);
export const getContactCount = () => request('/contacts/count');
export const createContact = (data) => request('/contacts', { method: 'POST', body: JSON.stringify(data) });
export const deleteContact = (id) => request(`/contacts/${id}`, { method: 'DELETE' });
export const unsubscribeContact = (id) => request(`/contacts/${id}/unsubscribe`, { method: 'POST' });

// Import
export const importContacts = async (campaignId, file, mapping) => {
    const formData = new FormData();
    formData.append('file', file);
    Object.entries(mapping).forEach(([key, value]) => {
        formData.append(key, value);
    });

    const response = await fetch(`${API_BASE}/contacts/import/${campaignId}`, {
        method: 'POST',
        body: formData,
    });

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Import failed' }));
        throw new Error(error.detail || 'Import failed');
    }

    return response.json();
};
