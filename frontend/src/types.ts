export interface User {
  id: string;
  email: string;
  is_active: boolean;
  created_at: string;
}

export interface Campaign {
  id: string;
  user_id: string;
  name: string;
  description?: string;
  destination_url: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  total_links: number;
  total_clicks: number;
}

export interface LinkItem {
  id: string;
  campaign_id: string;
  short_code: string;
  short_url: string;
  channel_tag: string;
  title?: string;
  is_active: boolean;
  click_count: number;
  created_at: string;
  updated_at: string;
}

export interface ChannelPerformance {
  link_id: string;
  short_code: string;
  short_url: string;
  channel_tag: string;
  title?: string;
  clicks: number;
  unique_clicks: number;
  share_percentage: number;
  is_active: boolean;
}

export interface TimeSeriesPoint {
  timestamp: string;
  clicks: number;
  unique_clicks: number;
}

export interface BreakdownItem {
  name: string;
  count: number;
  percentage: number;
}

export interface CampaignAnalytics {
  campaign_id: string;
  campaign_name: string;
  destination_url: string;
  is_active: boolean;
  total_clicks: number;
  unique_clicks: number;
  channels: ChannelPerformance[];
  timeline: TimeSeriesPoint[];
  devices: BreakdownItem[];
  browsers: BreakdownItem[];
  operating_systems: BreakdownItem[];
  top_referrers: BreakdownItem[];
  top_countries: BreakdownItem[];
}
