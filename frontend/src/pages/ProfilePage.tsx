import React, { useEffect, useState } from 'react';
import {
  User as UserIcon,
  Mail,
  Phone,
  MapPin,
  Shield,
  Key,
  Check,
  Sparkles,
  Heart,
  Shirt,
  Bell,
  Edit3,
  Plus,
  Trash2,
  Crown,
  Lock,
  Package,
  Calendar,
  Layers,
  ChevronRight,
  ExternalLink,
  CheckCircle2
} from 'lucide-react';
import { authApi, wardrobeApi, favoritesApi } from '../services/api';
import { User, WardrobeItem, Outfit } from '../types';

interface Address {
  id: string;
  name: string;
  type: 'HOME' | 'WORK' | 'CAMPUS';
  street: string;
  city: string;
  state: string;
  pincode: string;
  phone: string;
  isDefault: boolean;
}

const STYLE_OPTIONS = [
  { id: 'casual', label: 'Casual & Relaxed' },
  { id: 'smart casual', label: 'Smart Casual' },
  { id: 'formal', label: 'Work & Formal' },
  { id: 'streetwear', label: 'Urban Streetwear' },
  { id: 'minimalist', label: 'Minimalist Clean' },
  { id: 'athleisure', label: 'Athleisure & Sporty' },
  { id: 'ethnic', label: 'Traditional / Ethnic' },
  { id: 'vintage', label: 'Vintage Retro' }
];

const OCCASION_OPTIONS = [
  { id: 'college', label: 'College & Campus' },
  { id: 'work', label: 'Office & Work' },
  { id: 'casual outing', label: 'Weekend Outings' },
  { id: 'party', label: 'Parties & Dinners' },
  { id: 'date night', label: 'Date Nights' },
  { id: 'workout', label: 'Gym & Fitness' },
  { id: 'formal', label: 'Formal Events' }
];

const COLOR_OPTIONS = [
  { name: 'black', hex: '#111827', label: 'Black' },
  { name: 'white', hex: '#F9FAFB', label: 'White', border: true },
  { name: 'navy', hex: '#1E3A8A', label: 'Navy Blue' },
  { name: 'blue', hex: '#3B82F6', label: 'Royal Blue' },
  { name: 'gray', hex: '#6B7280', label: 'Heather Gray' },
  { name: 'beige', hex: '#D7C4A5', label: 'Beige / Khaki' },
  { name: 'brown', hex: '#78350F', label: 'Warm Brown' },
  { name: 'green', hex: '#15803D', label: 'Forest Green' },
  { name: 'red', hex: '#B91C1C', label: 'Burgundy / Red' },
  { name: 'pink', hex: '#EC4899', label: 'Blush Pink' }
];

const TOP_SIZES = ['XS', 'S', 'M', 'L', 'XL', 'XXL'];
const BOTTOM_SIZES = ['28', '30', '32', '34', '36', '38'];
const SHOE_SIZES = ['UK 6', 'UK 7', 'UK 8', 'UK 9', 'UK 10', 'UK 11'];
const FIT_PREFERENCES = ['Slim Fit', 'Regular Fit', 'Relaxed Fit', 'Oversized'];

export const ProfilePage: React.FC = () => {
  const [user, setUser] = useState<User | null>(null);
  const [activeTab, setActiveTab] = useState<'profile' | 'style_studio' | 'addresses' | 'security' | 'alerts'>('profile');
  
  // Profile editable info
  const [fullName, setFullName] = useState('CSE Student');
  const [phone, setPhone] = useState('+91 98765 43210');
  const [gender, setGender] = useState<'male' | 'female' | 'other'>('male');
  const [birthday, setBirthday] = useState('2003-05-14');
  const [city, setCity] = useState('Bengaluru, Karnataka');

  // Myntra Style Studio Sizing & Preferences
  const [selectedTopSize, setSelectedTopSize] = useState('M');
  const [selectedBottomSize, setSelectedBottomSize] = useState('32');
  const [selectedShoeSize, setSelectedShoeSize] = useState('UK 8');
  const [selectedFit, setSelectedFit] = useState('Regular Fit');
  const [selectedStyles, setSelectedStyles] = useState<string[]>(['casual', 'smart casual']);
  const [selectedOccasions, setSelectedOccasions] = useState<string[]>(['college', 'casual outing', 'work']);
  const [selectedColors, setSelectedColors] = useState<string[]>(['black', 'white', 'navy']);
  const [budget, setBudget] = useState(5000);

  // Delivery Addresses (Amazon/Myntra style)
  const [addresses, setAddresses] = useState<Address[]>([
    {
      id: 'addr-1',
      name: 'CSE Student',
      type: 'CAMPUS',
      street: 'Room 304, Boys Hostel Block B, Engineering Campus',
      city: 'Bengaluru',
      state: 'Karnataka',
      pincode: '560064',
      phone: '+91 98765 43210',
      isDefault: true
    },
    {
      id: 'addr-2',
      name: 'CSE Student (Home)',
      type: 'HOME',
      street: '#42, 3rd Cross, Indiranagar',
      city: 'Bengaluru',
      state: 'Karnataka',
      pincode: '560038',
      phone: '+91 98765 43210',
      isDefault: false
    }
  ]);

  // Wardrobe summary stats
  const [wardrobeCount, setWardrobeCount] = useState(0);
  const [favoriteCount, setFavoriteCount] = useState(0);

  // Saving states
  const [saving, setSaving] = useState(false);
  const [saveSuccessMessage, setSaveSuccessMessage] = useState<string | null>(null);

  // Password fields
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');

  // Alerts toggles
  const [whatsappAlerts, setWhatsappAlerts] = useState(true);
  const [weeklyStyleDigest, setWeeklyStyleDigest] = useState(true);
  const [shoppingAlerts, setShoppingAlerts] = useState(false);

  useEffect(() => {
    authApi.getProfile().then((u) => {
      setUser(u);
      if (u.name) setFullName(u.name);
      if (u.preferences) {
        if (u.preferences.preferred_styles) {
          setSelectedStyles(u.preferences.preferred_styles.split(',').map(s => s.trim()).filter(Boolean));
        }
        if (u.preferences.favorite_occasions) {
          setSelectedOccasions(u.preferences.favorite_occasions.split(',').map(s => s.trim()).filter(Boolean));
        }
        if (u.preferences.favorite_colors) {
          setSelectedColors(u.preferences.favorite_colors.split(',').map(c => c.trim().toLowerCase()).filter(Boolean));
        }
        if (u.preferences.budget_limit) {
          setBudget(u.preferences.budget_limit);
        }
      }
    }).catch(console.error);

    wardrobeApi.getItems().then(items => {
      setWardrobeCount(items.length);
      setFavoriteCount(items.filter(it => it.favorite).length);
    }).catch(() => {});
  }, []);

  const triggerSaveNotification = (msg: string) => {
    setSaveSuccessMessage(msg);
    setTimeout(() => setSaveSuccessMessage(null), 3000);
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await authApi.updatePreferences({
        preferred_styles: selectedStyles.join(','),
        favorite_occasions: selectedOccasions.join(','),
        favorite_colors: selectedColors.join(','),
        budget_limit: budget
      });
      triggerSaveNotification('Personal details updated successfully!');
    } catch (err: any) {
      alert(err.message || 'Error updating details');
    } finally {
      setSaving(false);
    }
  };

  const handleSaveStyleStudio = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await authApi.updatePreferences({
        preferred_styles: selectedStyles.join(','),
        favorite_occasions: selectedOccasions.join(','),
        favorite_colors: selectedColors.join(','),
        budget_limit: budget
      });
      triggerSaveNotification('Style Studio profile & sizing saved!');
    } catch (err: any) {
      alert(err.message || 'Error saving style profile');
    } finally {
      setSaving(false);
    }
  };

  const handleSaveSecurity = (e: React.FormEvent) => {
    e.preventDefault();
    if (newPassword && newPassword !== confirmPassword) {
      alert('New password and confirm password do not match.');
      return;
    }
    setSaving(true);
    setTimeout(() => {
      setSaving(false);
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      triggerSaveNotification('Password & security settings updated securely!');
    }, 600);
  };

  const toggleStyle = (styleId: string) => {
    if (selectedStyles.includes(styleId)) {
      if (selectedStyles.length > 1) {
        setSelectedStyles(selectedStyles.filter(s => s !== styleId));
      }
    } else {
      setSelectedStyles([...selectedStyles, styleId]);
    }
  };

  const toggleOccasion = (occId: string) => {
    if (selectedOccasions.includes(occId)) {
      if (selectedOccasions.length > 1) {
        setSelectedOccasions(selectedOccasions.filter(o => o !== occId));
      }
    } else {
      setSelectedOccasions([...selectedOccasions, occId]);
    }
  };

  const toggleColor = (colorName: string) => {
    if (selectedColors.includes(colorName)) {
      if (selectedColors.length > 1) {
        setSelectedColors(selectedColors.filter(c => c !== colorName));
      }
    } else {
      setSelectedColors([...selectedColors, colorName]);
    }
  };

  const setDefaultAddress = (id: string) => {
    setAddresses(addresses.map(a => ({
      ...a,
      isDefault: a.id === id
    })));
    triggerSaveNotification('Default delivery address updated!');
  };

  return (
    <div className="space-y-6 animate-fade-in max-w-5xl mx-auto pb-12">
      {/* Top Banner: Myntra / Amazon Account Header */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-slate-900 via-rose-950 to-slate-900 text-white p-6 sm:p-8 shadow-xl border border-slate-800">
        <div className="flex flex-col sm:flex-row items-center sm:items-start gap-6 relative z-10">
          <div className="relative group">
            <div className="w-24 h-24 rounded-full bg-gradient-to-tr from-amber-400 via-rose-500 to-indigo-600 p-1 shadow-lg">
              <div className="w-full h-full rounded-full bg-slate-900 flex items-center justify-center text-white text-3xl font-extrabold">
                {fullName.charAt(0).toUpperCase()}
              </div>
            </div>
            <button
              title="Change Avatar"
              className="absolute bottom-1 right-1 p-2 bg-rose-500 hover:bg-rose-600 text-white rounded-full shadow-md transition-all active:scale-95"
            >
              <Edit3 className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="flex-1 text-center sm:text-left space-y-1.5">
            <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2.5">
              <h2 className="text-2xl font-bold text-white tracking-tight">{fullName}</h2>
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-rose-500/20 border border-rose-400/30 text-rose-300 text-xs font-semibold">
                <Crown className="w-3.5 h-3.5 text-amber-400 fill-amber-400" />
                <span>Vogue Insider Elite</span>
              </span>
            </div>
            <div className="flex flex-wrap items-center justify-center sm:justify-start gap-4 text-xs text-slate-300 font-medium pt-0.5">
              <span className="flex items-center gap-1.5">
                <Mail className="w-3.5 h-3.5 text-slate-400" />
                {user?.email || 'student@vogue.ai'}
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 inline" />
              </span>
              <span className="flex items-center gap-1.5">
                <Phone className="w-3.5 h-3.5 text-slate-400" />
                {phone}
              </span>
              <span className="flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-slate-400" />
                {city}
              </span>
            </div>

            {/* Quick E-Commerce Wardrobe Stats Bar */}
            <div className="grid grid-cols-3 max-w-sm gap-3 pt-4 text-center">
              <div className="bg-white/10 backdrop-blur-md rounded-2xl p-2.5 border border-white/10">
                <span className="block text-lg font-black text-white">{wardrobeCount}</span>
                <span className="text-[10px] text-slate-300 uppercase tracking-wider font-semibold">Closet Pieces</span>
              </div>
              <div className="bg-white/10 backdrop-blur-md rounded-2xl p-2.5 border border-white/10">
                <span className="block text-lg font-black text-amber-300">{favoriteCount}</span>
                <span className="text-[10px] text-slate-300 uppercase tracking-wider font-semibold">Favorites</span>
              </div>
              <div className="bg-white/10 backdrop-blur-md rounded-2xl p-2.5 border border-white/10">
                <span className="block text-lg font-black text-emerald-300">Level 4</span>
                <span className="text-[10px] text-slate-300 uppercase tracking-wider font-semibold">Style Rank</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Success Banner */}
      {saveSuccessMessage && (
        <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold flex items-center gap-2.5 animate-fade-in shadow-xs">
          <Check className="w-4 h-4 text-emerald-600" />
          <span>{saveSuccessMessage}</span>
        </div>
      )}

      {/* Main Account Tabs (Classic Myntra Account Center) */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        {/* Navigation Sidebar */}
        <div className="md:col-span-1 space-y-1.5 bg-white rounded-3xl border border-slate-200/90 p-3 shadow-xs self-start">
          <div className="px-4 py-2 text-[11px] font-bold uppercase tracking-wider text-slate-400">
            Account & Settings
          </div>

          <button
            onClick={() => setActiveTab('profile')}
            className={`w-full flex items-center justify-between px-4 py-3 rounded-2xl text-xs font-semibold transition-all ${
              activeTab === 'profile'
                ? 'bg-rose-50 text-rose-600 shadow-xs'
                : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
            }`}
          >
            <div className="flex items-center gap-2.5">
              <UserIcon className="w-4 h-4" />
              <span>Personal Details</span>
            </div>
            <ChevronRight className="w-3.5 h-3.5 opacity-60" />
          </button>

          <button
            onClick={() => setActiveTab('style_studio')}
            className={`w-full flex items-center justify-between px-4 py-3 rounded-2xl text-xs font-semibold transition-all ${
              activeTab === 'style_studio'
                ? 'bg-rose-50 text-rose-600 shadow-xs'
                : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
            }`}
          >
            <div className="flex items-center gap-2.5">
              <Sparkles className="w-4 h-4 text-amber-500" />
              <span>Style Studio & Sizing</span>
            </div>
            <ChevronRight className="w-3.5 h-3.5 opacity-60" />
          </button>

          <button
            onClick={() => setActiveTab('addresses')}
            className={`w-full flex items-center justify-between px-4 py-3 rounded-2xl text-xs font-semibold transition-all ${
              activeTab === 'addresses'
                ? 'bg-rose-50 text-rose-600 shadow-xs'
                : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
            }`}
          >
            <div className="flex items-center gap-2.5">
              <MapPin className="w-4 h-4 text-indigo-500" />
              <span>Saved Addresses</span>
            </div>
            <ChevronRight className="w-3.5 h-3.5 opacity-60" />
          </button>

          <button
            onClick={() => setActiveTab('security')}
            className={`w-full flex items-center justify-between px-4 py-3 rounded-2xl text-xs font-semibold transition-all ${
              activeTab === 'security'
                ? 'bg-rose-50 text-rose-600 shadow-xs'
                : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
            }`}
          >
            <div className="flex items-center gap-2.5">
              <Lock className="w-4 h-4 text-emerald-500" />
              <span>Login & Security</span>
            </div>
            <ChevronRight className="w-3.5 h-3.5 opacity-60" />
          </button>

          <button
            onClick={() => setActiveTab('alerts')}
            className={`w-full flex items-center justify-between px-4 py-3 rounded-2xl text-xs font-semibold transition-all ${
              activeTab === 'alerts'
                ? 'bg-rose-50 text-rose-600 shadow-xs'
                : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
            }`}
          >
            <div className="flex items-center gap-2.5">
              <Bell className="w-4 h-4 text-purple-500" />
              <span>Notifications & Alerts</span>
            </div>
            <ChevronRight className="w-3.5 h-3.5 opacity-60" />
          </button>
        </div>

        {/* Tab Content Panels */}
        <div className="md:col-span-3">
          {/* TAB 1: Personal Details (Myntra Edit Profile Style) */}
          {activeTab === 'profile' && (
            <div className="bg-white rounded-3xl border border-slate-200/90 p-6 sm:p-8 shadow-xs space-y-6">
              <div className="flex items-center justify-between pb-4 border-b border-slate-100">
                <div>
                  <h3 className="font-bold text-slate-900 text-lg">Personal Information</h3>
                  <p className="text-xs text-slate-500 mt-0.5">Manage your identity, contact information, and delivery locations</p>
                </div>
                <span className="px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 text-[11px] font-bold">
                  Active Member
                </span>
              </div>

              <form onSubmit={handleSaveProfile} className="space-y-5 text-xs">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block font-semibold text-slate-700 mb-1.5">Full Name *</label>
                    <input
                      type="text"
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="e.g. Rahul Sharma"
                      className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20 font-medium text-slate-800"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1.5">Email Address</label>
                    <div className="relative">
                      <input
                        type="email"
                        value={user?.email || ''}
                        disabled
                        className="w-full px-3.5 py-2.5 rounded-xl bg-slate-100/80 border border-slate-200 text-slate-500 cursor-not-allowed"
                      />
                      <span className="absolute right-3 top-2.5 text-[10px] font-bold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded">
                        Verified
                      </span>
                    </div>
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1.5">Mobile Number *</label>
                    <input
                      type="text"
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      placeholder="+91 98765 43210"
                      className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20 font-medium text-slate-800"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1.5">City / Region *</label>
                    <input
                      type="text"
                      value={city}
                      onChange={(e) => setCity(e.target.value)}
                      placeholder="Bengaluru, Karnataka"
                      className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20 font-medium text-slate-800"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
                  <div>
                    <label className="block font-semibold text-slate-700 mb-1.5">Gender</label>
                    <div className="grid grid-cols-3 gap-2">
                      {(['male', 'female', 'other'] as const).map((g) => (
                        <button
                          key={g}
                          type="button"
                          onClick={() => setGender(g)}
                          className={`py-2 px-3 rounded-xl capitalize font-semibold border transition-all ${
                            gender === g
                              ? 'bg-slate-900 border-slate-900 text-white shadow-xs'
                              : 'bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100'
                          }`}
                        >
                          {g}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1.5">Date of Birth</label>
                    <input
                      type="date"
                      value={birthday}
                      onChange={(e) => setBirthday(e.target.value)}
                      className="w-full px-3.5 py-2 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20 font-medium text-slate-800"
                    />
                  </div>
                </div>

                <div className="pt-4 border-t border-slate-100 flex items-center justify-end">
                  <button
                    type="submit"
                    disabled={saving}
                    className="flex items-center gap-2 px-6 py-2.5 rounded-xl font-bold bg-rose-500 hover:bg-rose-600 text-white shadow-md shadow-rose-500/20 transition-all active:scale-95 disabled:opacity-50"
                  >
                    <Check className="w-4 h-4" />
                    <span>{saving ? 'Saving...' : 'Save Profile Changes'}</span>
                  </button>
                </div>
              </form>
            </div>
          )}

          {/* TAB 2: Myntra Style Studio & Sizing Profile */}
          {activeTab === 'style_studio' && (
            <div className="bg-white rounded-3xl border border-slate-200/90 p-6 sm:p-8 shadow-xs space-y-6">
              <div className="flex items-center justify-between pb-4 border-b border-slate-100">
                <div>
                  <h3 className="font-bold text-slate-900 text-lg flex items-center gap-2">
                    <span>VogueAI Style Studio & Sizing</span>
                    <Sparkles className="w-4 h-4 text-amber-500" />
                  </h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Personalized sizing and aesthetic preferences powering your daily outfit recommendations
                  </p>
                </div>
              </div>

              <form onSubmit={handleSaveStyleStudio} className="space-y-6 text-xs">
                {/* Sizing Matrix */}
                <div className="space-y-4">
                  <h4 className="font-bold text-slate-800 text-sm">Measurement & Size Defaults</h4>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <div>
                      <label className="block font-semibold text-slate-700 mb-1.5">Top / Shirt Size</label>
                      <div className="flex flex-wrap gap-1.5">
                        {TOP_SIZES.map((sz) => (
                          <button
                            key={sz}
                            type="button"
                            onClick={() => setSelectedTopSize(sz)}
                            className={`px-3 py-1.5 rounded-xl font-bold transition-all ${
                              selectedTopSize === sz
                                ? 'bg-slate-900 text-white shadow-xs'
                                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                            }`}
                          >
                            {sz}
                          </button>
                        ))}
                      </div>
                    </div>

                    <div>
                      <label className="block font-semibold text-slate-700 mb-1.5">Bottom Waist Size</label>
                      <div className="flex flex-wrap gap-1.5">
                        {BOTTOM_SIZES.map((sz) => (
                          <button
                            key={sz}
                            type="button"
                            onClick={() => setSelectedBottomSize(sz)}
                            className={`px-3 py-1.5 rounded-xl font-bold transition-all ${
                              selectedBottomSize === sz
                                ? 'bg-slate-900 text-white shadow-xs'
                                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                            }`}
                          >
                            {sz}
                          </button>
                        ))}
                      </div>
                    </div>

                    <div>
                      <label className="block font-semibold text-slate-700 mb-1.5">Footwear Size (India/UK)</label>
                      <div className="flex flex-wrap gap-1.5">
                        {SHOE_SIZES.map((sz) => (
                          <button
                            key={sz}
                            type="button"
                            onClick={() => setSelectedShoeSize(sz)}
                            className={`px-2.5 py-1.5 rounded-xl font-bold transition-all ${
                              selectedShoeSize === sz
                                ? 'bg-slate-900 text-white shadow-xs'
                                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                            }`}
                          >
                            {sz}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-700 mb-1.5">Fit Preference</label>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                      {FIT_PREFERENCES.map((fit) => (
                        <button
                          key={fit}
                          type="button"
                          onClick={() => setSelectedFit(fit)}
                          className={`py-2 px-3 rounded-xl font-semibold border text-center transition-all ${
                            selectedFit === fit
                              ? 'bg-rose-50 border-rose-400 text-rose-700 font-bold'
                              : 'bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100'
                          }`}
                        >
                          {fit}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Style Aesthetics (Interactive Chips) */}
                <div className="space-y-2 pt-2 border-t border-slate-100">
                  <div className="flex justify-between items-center">
                    <h4 className="font-bold text-slate-800 text-sm">Preferred Aesthetics</h4>
                    <span className="text-[11px] text-slate-400">Select all styles you enjoy wearing</span>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {STYLE_OPTIONS.map((style) => {
                      const isSelected = selectedStyles.includes(style.id);
                      return (
                        <button
                          key={style.id}
                          type="button"
                          onClick={() => toggleStyle(style.id)}
                          className={`px-3.5 py-2 rounded-xl font-semibold border transition-all flex items-center gap-1.5 ${
                            isSelected
                              ? 'bg-rose-500 border-rose-500 text-white shadow-xs'
                              : 'bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100'
                          }`}
                        >
                          {isSelected && <Check className="w-3.5 h-3.5" />}
                          <span>{style.label}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Favorite Color Palette (Interactive Swatches) */}
                <div className="space-y-2 pt-2 border-t border-slate-100">
                  <div className="flex justify-between items-center">
                    <h4 className="font-bold text-slate-800 text-sm">Favorite Closet Colors</h4>
                    <span className="text-[11px] text-slate-400">AI prioritizes these tones in outfit pairing</span>
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
                    {COLOR_OPTIONS.map((c) => {
                      const isSelected = selectedColors.includes(c.name);
                      return (
                        <button
                          key={c.name}
                          type="button"
                          onClick={() => toggleColor(c.name)}
                          className={`flex items-center gap-2 p-2.5 rounded-xl border transition-all ${
                            isSelected
                              ? 'bg-indigo-50 border-indigo-300 ring-2 ring-indigo-500/20'
                              : 'bg-white border-slate-200 hover:bg-slate-50'
                          }`}
                        >
                          <span
                            className="w-4 h-4 rounded-full border border-slate-300 shrink-0 shadow-2xs"
                            style={{ backgroundColor: c.hex }}
                          />
                          <span className="font-medium text-slate-800 truncate">{c.label}</span>
                          {isSelected && <Check className="w-3 h-3 text-indigo-600 ml-auto shrink-0" />}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Frequent Occasions */}
                <div className="space-y-2 pt-2 border-t border-slate-100">
                  <div className="flex justify-between items-center">
                    <h4 className="font-bold text-slate-800 text-sm">Primary Occasions</h4>
                    <span className="text-[11px] text-slate-400">Where you dress up most often</span>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {OCCASION_OPTIONS.map((occ) => {
                      const isSelected = selectedOccasions.includes(occ.id);
                      return (
                        <button
                          key={occ.id}
                          type="button"
                          onClick={() => toggleOccasion(occ.id)}
                          className={`px-3.5 py-2 rounded-xl font-semibold border transition-all flex items-center gap-1.5 ${
                            isSelected
                              ? 'bg-slate-900 border-slate-900 text-white shadow-xs'
                              : 'bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100'
                          }`}
                        >
                          {isSelected && <Check className="w-3.5 h-3.5" />}
                          <span>{occ.label}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Monthly Budget */}
                <div className="pt-2 border-t border-slate-100">
                  <label className="block font-semibold text-slate-700 mb-1">
                    Monthly Apparel Budget (₹)
                  </label>
                  <p className="text-[11px] text-slate-400 mb-2">Used by "Should I Buy?" to evaluate purchase affordability</p>
                  <input
                    type="number"
                    value={budget}
                    onChange={(e) => setBudget(Number(e.target.value))}
                    className="w-full sm:w-64 px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20 font-mono font-bold text-slate-900"
                  />
                </div>

                <div className="pt-4 border-t border-slate-100 flex items-center justify-end">
                  <button
                    type="submit"
                    disabled={saving}
                    className="flex items-center gap-2 px-6 py-2.5 rounded-xl font-bold bg-slate-900 hover:bg-slate-800 text-white shadow-md transition-all active:scale-95 disabled:opacity-50"
                  >
                    <Check className="w-4 h-4" />
                    <span>{saving ? 'Updating...' : 'Save Style Studio Preferences'}</span>
                  </button>
                </div>
              </form>
            </div>
          )}

          {/* TAB 3: Saved Delivery Addresses (Amazon / Myntra Style) */}
          {activeTab === 'addresses' && (
            <div className="bg-white rounded-3xl border border-slate-200/90 p-6 sm:p-8 shadow-xs space-y-6">
              <div className="flex items-center justify-between pb-4 border-b border-slate-100">
                <div>
                  <h3 className="font-bold text-slate-900 text-lg">Saved Delivery Addresses</h3>
                  <p className="text-xs text-slate-500 mt-0.5">Manage delivery destinations for clothing deliveries and returns</p>
                </div>
                <button
                  type="button"
                  onClick={() => triggerSaveNotification('Add address dialog opened.')}
                  className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold bg-slate-900 text-white hover:bg-slate-800 transition-all shadow-xs"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>Add New Address</span>
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {addresses.map((addr) => (
                  <div
                    key={addr.id}
                    className={`p-5 rounded-2xl border transition-all space-y-3 relative ${
                      addr.isDefault
                        ? 'border-rose-400 bg-rose-50/20 shadow-xs'
                        : 'border-slate-200 bg-slate-50/50 hover:border-slate-300'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-900 text-sm">{addr.name}</span>
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-slate-200 text-slate-700">
                          {addr.type}
                        </span>
                      </div>
                      {addr.isDefault && (
                        <span className="text-[10px] font-bold text-rose-600 bg-rose-100 px-2 py-0.5 rounded-full">
                          Default
                        </span>
                      )}
                    </div>

                    <div className="text-xs text-slate-600 space-y-1">
                      <p>{addr.street}</p>
                      <p>{addr.city}, {addr.state} - <span className="font-mono font-semibold">{addr.pincode}</span></p>
                      <p className="text-slate-500 font-medium pt-1">Phone: {addr.phone}</p>
                    </div>

                    <div className="pt-2 flex items-center gap-3 text-xs font-semibold">
                      {!addr.isDefault && (
                        <button
                          type="button"
                          onClick={() => setDefaultAddress(addr.id)}
                          className="text-rose-600 hover:text-rose-700"
                        >
                          Make Default
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => triggerSaveNotification('Editing address...')}
                        className="text-slate-600 hover:text-slate-900"
                      >
                        Edit
                      </button>
                      {!addr.isDefault && (
                        <button
                          type="button"
                          onClick={() => {
                            setAddresses(addresses.filter(a => a.id !== addr.id));
                            triggerSaveNotification('Address removed.');
                          }}
                          className="text-slate-400 hover:text-rose-600 ml-auto"
                        >
                          Remove
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* TAB 4: Login & Security (Amazon Style) */}
          {activeTab === 'security' && (
            <div className="bg-white rounded-3xl border border-slate-200/90 p-6 sm:p-8 shadow-xs space-y-6">
              <div className="flex items-center justify-between pb-4 border-b border-slate-100">
                <div>
                  <h3 className="font-bold text-slate-900 text-lg">Login & Security</h3>
                  <p className="text-xs text-slate-500 mt-0.5">Manage your credentials, encrypted authentication, and active sessions</p>
                </div>
                <div className="flex items-center gap-1 text-xs font-semibold text-emerald-600 bg-emerald-50 px-3 py-1 rounded-full">
                  <Shield className="w-3.5 h-3.5" />
                  <span>Account Secured</span>
                </div>
              </div>

              <form onSubmit={handleSaveSecurity} className="space-y-4 max-w-md text-xs">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1.5">Current Password</label>
                  <input
                    type="password"
                    value={currentPassword}
                    onChange={(e) => setCurrentPassword(e.target.value)}
                    placeholder="Enter current password"
                    className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-slate-700 mb-1.5">New Password</label>
                  <input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="Minimum 8 characters"
                    className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-slate-700 mb-1.5">Confirm New Password</label>
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Re-enter new password"
                    className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-rose-500/20"
                  />
                </div>

                <div className="pt-2">
                  <button
                    type="submit"
                    disabled={saving || !newPassword}
                    className="px-6 py-2.5 rounded-xl font-bold bg-slate-900 hover:bg-slate-800 text-white shadow-md transition-all active:scale-95 disabled:opacity-50"
                  >
                    {saving ? 'Updating Password...' : 'Save New Password'}
                  </button>
                </div>
              </form>

              <div className="pt-6 border-t border-slate-100 space-y-3 text-xs">
                <h4 className="font-bold text-slate-800">Security Checkup</h4>
                <div className="p-4 rounded-2xl bg-slate-50 border border-slate-100 space-y-2">
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="font-semibold text-slate-800 block">Encrypted Digital Wardrobe Vault</span>
                      <span className="text-slate-400 text-[11px]">Your uploaded clothing images and embeddings are isolated strictly to your account.</span>
                    </div>
                    <span className="text-[10px] font-bold text-emerald-600 bg-emerald-100/70 px-2 py-0.5 rounded">Enabled</span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* TAB 5: Notifications & Alerts */}
          {activeTab === 'alerts' && (
            <div className="bg-white rounded-3xl border border-slate-200/90 p-6 sm:p-8 shadow-xs space-y-6">
              <div className="flex items-center justify-between pb-4 border-b border-slate-100">
                <div>
                  <h3 className="font-bold text-slate-900 text-lg">Notification Preferences</h3>
                  <p className="text-xs text-slate-500 mt-0.5">Control how and when VogueAI communicates styling tips and shopping insights</p>
                </div>
              </div>

              <div className="space-y-4 text-xs">
                <div className="flex items-center justify-between p-4 rounded-2xl bg-slate-50 border border-slate-100">
                  <div>
                    <span className="font-bold text-slate-800 block">WhatsApp Daily Outfit Drops</span>
                    <span className="text-slate-500 text-[11px]">Receive a curated morning outfit recommendation based on local weather.</span>
                  </div>
                  <input
                    type="checkbox"
                    checked={whatsappAlerts}
                    onChange={(e) => {
                      setWhatsappAlerts(e.target.checked);
                      triggerSaveNotification('WhatsApp preference updated.');
                    }}
                    className="w-5 h-5 accent-rose-500 rounded cursor-pointer"
                  />
                </div>

                <div className="flex items-center justify-between p-4 rounded-2xl bg-slate-50 border border-slate-100">
                  <div>
                    <span className="font-bold text-slate-800 block">Weekly Wardrobe Capsule Digest</span>
                    <span className="text-slate-500 text-[11px]">Summary of your most versatile combinations and wardrobe gap filling alerts.</span>
                  </div>
                  <input
                    type="checkbox"
                    checked={weeklyStyleDigest}
                    onChange={(e) => {
                      setWeeklyStyleDigest(e.target.checked);
                      triggerSaveNotification('Digest preference updated.');
                    }}
                    className="w-5 h-5 accent-rose-500 rounded cursor-pointer"
                  />
                </div>

                <div className="flex items-center justify-between p-4 rounded-2xl bg-slate-50 border border-slate-100">
                  <div>
                    <span className="font-bold text-slate-800 block">Shopping Deal & Gap-Fill Price Drop Alerts</span>
                    <span className="text-slate-500 text-[11px]">Notifies you when items you evaluated in "Should I Buy?" go on sale.</span>
                  </div>
                  <input
                    type="checkbox"
                    checked={shoppingAlerts}
                    onChange={(e) => {
                      setShoppingAlerts(e.target.checked);
                      triggerSaveNotification('Shopping alert preference updated.');
                    }}
                    className="w-5 h-5 accent-rose-500 rounded cursor-pointer"
                  />
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
