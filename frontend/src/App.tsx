import React, { useState, useEffect } from 'react';
import { Sidebar } from './components/Sidebar';
import { Navbar } from './components/Navbar';
import { UploadModal } from './components/UploadModal';
import { ItemDetailModal } from './components/ItemDetailModal';

import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { DashboardPage } from './pages/DashboardPage';
import { WardrobePage } from './pages/WardrobePage';
import { AddClothingPage } from './pages/AddClothingPage';
import { OutfitGeneratorPage } from './pages/OutfitGeneratorPage';
import { SavedOutfitsPage } from './pages/SavedOutfitsPage';
import { WardrobeAnalysisPage } from './pages/WardrobeAnalysisPage';
import { ShouldIBuyPage } from './pages/ShouldIBuyPage';
import { FavoritesPage } from './pages/FavoritesPage';
import { ProfilePage } from './pages/ProfilePage';

import { User, WardrobeItem } from './types';
import { authApi, wardrobeApi } from './services/api';

export const App: React.FC = () => {
  const [token, setToken] = useState<string | null>(localStorage.getItem('token'));
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [currentPage, setCurrentPage] = useState<string>('dashboard');
  const [authView, setAuthView] = useState<'landing' | 'login' | 'register'>('landing');

  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [selectedDetailItem, setSelectedDetailItem] = useState<WardrobeItem | null>(null);
  const [searchTerm, setSearchTerm] = useState('');

  // Validate session on load
  useEffect(() => {
    if (token) {
      authApi.getProfile()
        .then((u) => {
          setCurrentUser(u);
        })
        .catch(() => {
          // Token invalid or expired
          handleLogout();
        });
    }
  }, [token]);

  const handleLoginSuccess = (newToken: string, user: any) => {
    setToken(newToken);
    setCurrentUser(user);
    setCurrentPage('dashboard');
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setCurrentUser(null);
    setAuthView('landing');
  };

  // If user is not logged in, render Landing, Login, or Register
  if (!token) {
    if (authView === 'login') {
      return (
        <LoginPage
          onLoginSuccess={handleLoginSuccess}
          onSwitchToRegister={() => setAuthView('register')}
        />
      );
    }
    if (authView === 'register') {
      return (
        <RegisterPage
          onRegisterSuccess={handleLoginSuccess}
          onSwitchToLogin={() => setAuthView('login')}
        />
      );
    }
    return (
      <LandingPage
        onGetStarted={() => setAuthView('register')}
        onLogin={() => setAuthView('login')}
      />
    );
  }

  // Get Page Title for Navbar
  const getPageTitle = (page: string) => {
    switch (page) {
      case 'dashboard': return 'Wardrobe Intelligence Dashboard';
      case 'wardrobe': return 'Digital Wardrobe Inventory';
      case 'add-clothing': return 'Add Clothing Garment';
      case 'outfits': return 'AI Outfit Generator';
      case 'saved-outfits': return 'Saved Lookbook & Outfits';
      case 'analysis': return 'Wardrobe Gap Analysis & Alerts';
      case 'should-i-buy': return 'Should I Buy? Decision Support';
      case 'favorites': return 'Favorites Collection';
      case 'profile': return 'User Profile & AI Preferences';
      default: return 'Wardrobe Intelligence';
    }
  };

  return (
    <div className="flex min-h-screen bg-slate-50 font-sans selection:bg-rose-500 selection:text-white">
      {/* Sleek Sidebar Navigation */}
      <Sidebar
        currentPage={currentPage}
        onNavigate={setCurrentPage}
        onLogout={handleLogout}
        userEmail={currentUser?.email}
        userName={currentUser?.name || 'Academic User'}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <Navbar
          title={getPageTitle(currentPage)}
          subtitle={currentUser?.name ? `Signed in as ${currentUser.name} (Isolated Wardrobe)` : undefined}
          onOpenAddModal={() => setIsAddModalOpen(true)}
          searchTerm={searchTerm}
          onSearchChange={currentPage === 'wardrobe' ? setSearchTerm : undefined}
        />

        <main className="p-6 sm:p-10 max-w-7xl w-full mx-auto flex-1">
          {currentPage === 'dashboard' && (
            <DashboardPage
              onNavigate={setCurrentPage}
              onSelectItem={setSelectedDetailItem}
              onOpenAddModal={() => setIsAddModalOpen(true)}
            />
          )}

          {currentPage === 'wardrobe' && (
            <WardrobePage
              onSelectItem={setSelectedDetailItem}
              onOpenAddModal={() => setIsAddModalOpen(true)}
            />
          )}

          {currentPage === 'add-clothing' && (
            <AddClothingPage
              onBack={() => setCurrentPage('wardrobe')}
              onItemAdded={(item) => {
                setSelectedDetailItem(item);
                setCurrentPage('wardrobe');
              }}
            />
          )}

          {currentPage === 'outfits' && (
            <OutfitGeneratorPage onSelectItem={setSelectedDetailItem} />
          )}

          {currentPage === 'saved-outfits' && (
            <SavedOutfitsPage />
          )}

          {currentPage === 'analysis' && (
            <WardrobeAnalysisPage />
          )}

          {currentPage === 'should-i-buy' && (
            <ShouldIBuyPage />
          )}

          {currentPage === 'favorites' && (
            <FavoritesPage onSelectItem={setSelectedDetailItem} />
          )}

          {currentPage === 'profile' && (
            <ProfilePage />
          )}
        </main>
      </div>

      {/* Upload Modal (Triggerable from anywhere via Navbar) */}
      <UploadModal
        isOpen={isAddModalOpen}
        onClose={() => setIsAddModalOpen(false)}
        onItemAdded={(item) => {
          setSelectedDetailItem(item);
        }}
      />

      {/* Item Detail Modal */}
      <ItemDetailModal
        item={selectedDetailItem}
        onClose={() => setSelectedDetailItem(null)}
        onFavoriteToggle={async (id) => {
          await wardrobeApi.toggleFavorite(id);
          setSelectedDetailItem((prev) => prev ? { ...prev, favorite: !prev.favorite } : null);
        }}
        onLogWear={async (id) => {
          const updated = await wardrobeApi.incrementWear(id);
          setSelectedDetailItem(updated);
        }}
        onSelectSimilarItem={(it) => setSelectedDetailItem(it)}
      />
    </div>
  );
};
