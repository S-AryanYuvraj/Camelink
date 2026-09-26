import React, { useState, useEffect } from 'react';
import { api } from './services/api';
import type { User, Campaign } from './types';
import { Navbar } from './components/Navbar';
import { AuthPage } from './pages/AuthPage';
import { CampaignListPage } from './pages/CampaignListPage';
import { CampaignDetailPage } from './pages/CampaignDetailPage';

export const App: React.FC = () => {
  const [user, setUser] = useState<User | null>(null);
  const [loadingUser, setLoadingUser] = useState(true);
  const [selectedCampaign, setSelectedCampaign] = useState<Campaign | null>(null);

  useEffect(() => {
    const checkAuth = async () => {
      try {
        const currentUser = await api.getMe();
        setUser(currentUser);
      } catch (err) {
        api.clearToken();
        setUser(null);
      } finally {
        setLoadingUser(false);
      }
    };

    checkAuth();
  }, []);

  const handleLogout = () => {
    api.clearToken();
    setUser(null);
    setSelectedCampaign(null);
  };

  if (loadingUser) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center text-slate-400 text-sm">
        Initializing Camelink...
      </div>
    );
  }

  if (!user) {
    return <AuthPage onAuthSuccess={(authenticatedUser) => setUser(authenticatedUser)} />;
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <Navbar
        user={user}
        onLogout={handleLogout}
        activeCampaignName={selectedCampaign?.name}
        onBackToCampaigns={() => setSelectedCampaign(null)}
      />

      <main className="flex-1 pb-16">
        {selectedCampaign ? (
          <CampaignDetailPage
            campaign={selectedCampaign}
            onUpdateCampaign={(updated) => setSelectedCampaign(updated)}
            onBack={() => setSelectedCampaign(null)}
          />
        ) : (
          <CampaignListPage
            onSelectCampaign={(campaign) => setSelectedCampaign(campaign)}
          />
        )}
      </main>
    </div>
  );
};

export default App;
