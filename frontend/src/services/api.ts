import type { Campaign, CampaignAnalytics, LinkItem, User } from '../types';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

class ApiClient {
  private getToken(): string | null {
    return localStorage.getItem('camelink_token');
  }

  setToken(token: string) {
    localStorage.setItem('camelink_token', token);
  }

  clearToken() {
    localStorage.removeItem('camelink_token');
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const token = this.getToken();
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(options.headers as Record<string, string> || {}),
    };

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers,
    });

    if (response.status === 204) {
      return {} as T;
    }

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      const message = errorData.detail || `Request failed with status ${response.status}`;
      throw new Error(message);
    }

    return response.json();
  }

  // Auth
  async login(email: string, password: string): Promise<{ access_token: string; user: User }> {
    const data = await this.request<{ access_token: string; user: User }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    this.setToken(data.access_token);
    return data;
  }

  async register(email: string, password: string): Promise<User> {
    return this.request<User>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
  }

  async getMe(): Promise<User> {
    return this.request<User>('/auth/me');
  }

  // Campaigns
  async listCampaigns(): Promise<Campaign[]> {
    return this.request<Campaign[]>('/campaigns/');
  }

  async createCampaign(data: { name: string; destination_url: string; description?: string }): Promise<Campaign> {
    return this.request<Campaign>('/campaigns/', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getCampaign(id: string): Promise<Campaign> {
    return this.request<Campaign>(`/campaigns/${id}`);
  }

  async updateCampaign(id: string, data: Partial<Campaign>): Promise<Campaign> {
    return this.request<Campaign>(`/campaigns/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteCampaign(id: string): Promise<void> {
    return this.request<void>(`/campaigns/${id}`, {
      method: 'DELETE',
    });
  }

  // Links
  async listLinks(campaignId: string): Promise<LinkItem[]> {
    return this.request<LinkItem[]>(`/campaigns/${campaignId}/links`);
  }

  async createLink(campaignId: string, data: { channel_tag: string; title?: string; custom_code?: string }): Promise<LinkItem> {
    return this.request<LinkItem>(`/campaigns/${campaignId}/links`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateLink(linkId: string, data: { is_active?: boolean; title?: string; channel_tag?: string }): Promise<LinkItem> {
    return this.request<LinkItem>(`/links/${linkId}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  }

  async deleteLink(linkId: string): Promise<void> {
    return this.request<void>(`/links/${linkId}`, {
      method: 'DELETE',
    });
  }

  // Analytics
  async getCampaignAnalytics(campaignId: string, days: number = 30): Promise<CampaignAnalytics> {
    return this.request<CampaignAnalytics>(`/analytics/campaigns/${campaignId}?days=${days}`);
  }

  async downloadExportCsv(campaignId: string): Promise<void> {
    // The export endpoint requires auth, so fetch it with the bearer token
    // and save the blob. Opening the URL directly sends no Authorization
    // header and returns 401.
    const token = this.getToken();
    const response = await fetch(
      `${API_BASE}/analytics/campaigns/${campaignId}/export`,
      { headers: token ? { Authorization: `Bearer ${token}` } : {} },
    );
    if (!response.ok) {
      throw new Error(`CSV export failed with status ${response.status}`);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = 'camelink_clicks.csv';
    anchor.click();
    URL.revokeObjectURL(url);
  }
}

export const api = new ApiClient();
