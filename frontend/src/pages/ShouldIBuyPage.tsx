import React, { useState, useRef, useEffect } from 'react';
import {
  ShoppingBag,
  Sparkles,
  CheckCircle,
  AlertCircle,
  XCircle,
  Upload,
  Camera,
  Link2,
  Loader2,
  TrendingDown,
  ShoppingCart,
  Clock,
  Tag,
  Trash2,
  X,
  Shirt
} from 'lucide-react';
import { shoppingApi, wardrobeApi, API_BASE } from '../services/api';
import { ShouldIBuyResult, CostPerWearData, AIImageAnalysis } from '../types';

export interface BuyLaterItem {
  id: string;
  category: string;
  subcategory: string;
  dominantColor: string;
  price: number;
  salePrice: number;
  expectedWears: number;
  costPerWear: number;
  decision: 'BUY' | 'MAYBE' | 'SKIP';
  reason: string;
  style: string;
  occasion: string;
  previewUrl?: string;
  imagePath?: string;
  embedding?: number[];
  status: 'buy_later' | 'buy_on_sale';
  addedAt: string;
}

const DEFAULT_EXPECTED_WEARS = 25;

const FOCUS_PRESETS = [
  'Dress / Frock',
  'Full Set / Co-ord',
  'Top / Shirt',
  'Jacket / Blazer',
  'Jeans / Trousers',
  'Shoes',
  'Bag / Handbag',
  'Accessory',
];

const inferLocalCategoryFromHint = (text: string): string => {
  const low = text.toLowerCase();
  if (/(co-ord|coord|full set|kurta set|kurti set|lehenga|saree|traditional)/.test(low)) return 'Traditional Wear';
  if (/(frock|dress|gown|maxi|midi|jumpsuit|romper)/.test(low)) return 'Dresses';
  if (/(jacket|blazer|coat|cardigan|shrug|bomber)/.test(low)) return 'Jackets';
  if (/(sweater|hoodie|sweatshirt|pullover)/.test(low)) return 'Sweaters';
  if (/(shoe|sneaker|heel|boot|loafer|sandal|flat|footwear)/.test(low)) return 'Shoes';
  if (/(bag|handbag|tote|clutch|sling|backpack|purse)/.test(low)) return 'Bags';
  if (/(watch|belt|sunglasses|scarf|jewelry|jewellery|accessory|cap|hat)/.test(low)) return 'Accessories';
  if (/(jeans|denim)/.test(low)) return 'Jeans';
  if (/(trouser|pant|chino|cargo|palazzo|bottom)/.test(low)) return 'Trousers';
  if (/(skirt|short)/.test(low)) return 'Skirts';
  if (/(t-shirt|tshirt|tee)/.test(low)) return 'T-Shirts';
  if (/(blouse|crop top|tunic)/.test(low)) return 'Blouses';
  if (/(shirt|kurta|kurti)/.test(low)) return 'Shirts';
  if (/top/.test(low)) return 'Tops';
  return '';
};

export const ShouldIBuyPage: React.FC = () => {
  const [inputMode, setInputMode] = useState<'upload' | 'camera' | 'url'>('upload');
  const [focusItem, setFocusItem] = useState('');
  const [category, setCategory] = useState('');
  const [subcategory, setSubcategory] = useState('');
  const [dominantColor, setDominantColor] = useState('');
  const [price, setPrice] = useState<number>(0);
  const [style, setStyle] = useState('casual');
  const [occasion, setOccasion] = useState('casual outing');
  const [savedImagePath, setSavedImagePath] = useState<string | null>(null);
  const [candidateEmbedding, setCandidateEmbedding] = useState<number[] | null>(null);

  const [candidateFile, setCandidateFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [imageUrlInput, setImageUrlInput] = useState('');
  const [analyzingImage, setAnalyzingImage] = useState(false);
  const [scanError, setScanError] = useState<string | null>(null);
  const [evaluating, setEvaluating] = useState(false);
  const [result, setResult] = useState<ShouldIBuyResult | null>(null);
  const [cpwData, setCpwData] = useState<CostPerWearData | null>(null);

  // Camera capture state
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const captureFallbackRef = useRef<HTMLInputElement>(null);

  // Buy Later & Sale Cart state
  const [buyLaterCart, setBuyLaterCart] = useState<BuyLaterItem[]>(() => {
    try {
      const saved = localStorage.getItem('vogue_buy_later_cart');
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });
  const [isCartOpen, setIsCartOpen] = useState(false);
  const [cartFilter, setCartFilter] = useState<'all' | 'buy_later' | 'buy_on_sale'>('all');
  const [toastMessage, setToastMessage] = useState<string | null>(null);
  const [movingToWardrobe, setMovingToWardrobe] = useState(false);

  const expectedWears = DEFAULT_EXPECTED_WEARS;

  useEffect(() => {
    try {
      localStorage.setItem('vogue_buy_later_cart', JSON.stringify(buyLaterCart));
    } catch (e) {
      console.error('Error saving cart to local storage:', e);
    }
  }, [buyLaterCart]);

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
  };

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
    };
  }, []);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 3500);
  };

  const applyAnalysisResult = (analysis: AIImageAnalysis, localPreview?: string) => {
    if (analysis.category) setCategory(analysis.category);
    if (analysis.subcategory) setSubcategory(analysis.subcategory);
    if (analysis.dominant_color) setDominantColor(analysis.dominant_color);
    if (analysis.style) setStyle(analysis.style);
    if (analysis.occasion) setOccasion(analysis.occasion);
    if (analysis.image_path) {
      setSavedImagePath(analysis.image_path);
      if (!localPreview) {
        setPreviewUrl(`${API_BASE}/${analysis.image_path.replace(/^\.?\//, '')}`);
      }
    }
    if (analysis.embedding) setCandidateEmbedding(analysis.embedding);
    if (analysis.detected_price && analysis.detected_price > 0) {
      setPrice(Math.round(analysis.detected_price));
    }
    setResult(null);
  };

  const processCandidateFile = async (file: File) => {
    const localUrl = URL.createObjectURL(file);
    setCandidateFile(file);
    setPreviewUrl(localUrl);
    setScanError(null);
    setAnalyzingImage(true);

    const fd = new FormData();
    fd.append('file', file);
    if (focusItem.trim()) {
      fd.append('focus_item', focusItem.trim());
    }
    try {
      const analysis = await shoppingApi.analyzeCandidate(fd);
      applyAnalysisResult(analysis, localUrl);
    } catch (err: any) {
      setScanError(err.message || 'Could not analyze garment image.');
    } finally {
      setAnalyzingImage(false);
    }
  };

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      await processCandidateFile(e.target.files[0]);
      e.target.value = '';
    }
  };

  const handleStartCamera = async () => {
    setCameraError(null);
    setScanError(null);
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setCameraError('Live camera preview is unavailable in this browser. Use Device Camera below.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment' }
      });
      streamRef.current = stream;
      setCameraActive(true);
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }
      }, 50);
    } catch {
      setCameraError('Camera access denied or no webcam found. Use Device Camera or Upload instead.');
    }
  };

  const handleCapturePhoto = async () => {
    if (!videoRef.current) return;
    const video = videoRef.current;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 640;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(async (blob) => {
      if (!blob) return;
      stopCamera();
      const captured = new File([blob], `capture_${Date.now()}.jpg`, { type: 'image/jpeg' });
      await processCandidateFile(captured);
    }, 'image/jpeg', 0.92);
  };

  const handleAnalyzeUrl = async () => {
    const trimmed = imageUrlInput.trim();
    if (!trimmed) return;
    setScanError(null);
    setCandidateFile(null);
    setAnalyzingImage(true);
    try {
      const analysis = await shoppingApi.analyzeCandidateUrl(trimmed, focusItem.trim());
      applyAnalysisResult(analysis);
    } catch (err: any) {
      setScanError(err.message || 'Could not fetch garment image from that URL.');
    } finally {
      setAnalyzingImage(false);
    }
  };

  const handleAnalyzeDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    const resolvedFocus = focusItem.trim();
    const effectiveCategory = inferLocalCategoryFromHint(resolvedFocus) || category;
    const effectiveColor = dominantColor || 'black';
    if (!effectiveCategory) {
      setScanError('Please upload/capture/link an image or type what you want to buy first.');
      return;
    }
    setScanError(null);
    setEvaluating(true);
    setResult(null);

    try {
      const effectivePrice = Number(price) > 0 ? Number(price) : 0;
      const buyRes = await shoppingApi.shouldIBuy({
        category: effectiveCategory,
        subcategory: resolvedFocus || subcategory,
        dominant_color: effectiveColor,
        focus_item: resolvedFocus,
        price: effectivePrice,
        expected_wears: expectedWears,
        style,
        occasion,
        image_path: savedImagePath || undefined,
        embedding: candidateEmbedding || undefined
      });
      setResult(buyRes);
      if (effectivePrice > 0) {
        const cpwRes = await shoppingApi.calculateCostPerWear(effectivePrice, expectedWears);
        setCpwData(cpwRes);
      } else {
        setCpwData(null);
      }
    } catch (err: any) {
      alert(err.message || 'Error running Should I Buy evaluation.');
    } finally {
      setEvaluating(false);
    }
  };

  const handleAddToCart = (mode: 'buy_later' | 'buy_on_sale') => {
    const saleDiscount = 0.25;
    const estimatedSalePrice = Math.round(price * (1 - saleDiscount));

    const newItem: BuyLaterItem = {
      id: `cart-${Date.now()}`,
      category: category || 'Clothing',
      subcategory: subcategory || `${dominantColor} ${category}`,
      dominantColor: dominantColor || 'black',
      price,
      salePrice: estimatedSalePrice,
      expectedWears,
      costPerWear: result?.cost_per_wear || Math.round((price / maxWears(expectedWears)) * 10) / 10,
      decision: result?.decision || 'MAYBE',
      reason: result?.reason || 'Saved from Should I Buy evaluator',
      style,
      occasion,
      previewUrl: previewUrl || undefined,
      imagePath: savedImagePath || undefined,
      embedding: candidateEmbedding || undefined,
      status: mode,
      addedAt: new Date().toLocaleDateString()
    };

    setBuyLaterCart([newItem, ...buyLaterCart]);
    showToast(
      mode === 'buy_on_sale'
        ? (price > 0
            ? `Added to Sale Watchlist! Target sale price set at ₹${estimatedSalePrice} (25% off).`
            : 'Added to Sale Watchlist!')
        : 'Saved to Buy Later Cart!'
    );
  };

  const handleRemoveFromCart = (id: string) => {
    setBuyLaterCart(buyLaterCart.filter(item => item.id !== id));
    showToast('Item removed from cart.');
  };

  const handleConvertCartItemToWardrobe = async (item: BuyLaterItem) => {
    setMovingToWardrobe(true);
    try {
      await wardrobeApi.createItem({
        category: item.category,
        subcategory: item.subcategory,
        dominant_color: item.dominantColor,
        style: item.style,
        occasion: item.occasion,
        season: 'all-season',
        purchase_price: item.price,
        wear_count: 0,
        image_path: item.imagePath,
        embedding: item.embedding ? JSON.stringify(item.embedding) : undefined
      });

      setBuyLaterCart(buyLaterCart.filter(i => i.id !== item.id));
      showToast(`"${item.subcategory}" added to your digital wardrobe!`);
    } catch (err: any) {
      alert(err.message || 'Error adding to wardrobe');
    } finally {
      setMovingToWardrobe(false);
    }
  };

  const handleDirectMoveToWardrobe = async () => {
    setMovingToWardrobe(true);
    try {
      if (candidateFile) {
        const fd = new FormData();
        fd.append('file', candidateFile);
        fd.append('category', category);
        fd.append('subcategory', subcategory || `${dominantColor} ${category}`);
        fd.append('dominant_color', dominantColor);
        fd.append('style', style);
        fd.append('occasion', occasion);
        fd.append('season', 'all-season');
        fd.append('purchase_price', String(price));
        await wardrobeApi.uploadItem(fd);
      } else {
        await wardrobeApi.createItem({
          category: category || 'Tops',
          subcategory: subcategory || `${dominantColor} ${category}`,
          dominant_color: dominantColor || 'black',
          style,
          occasion,
          season: 'all-season',
          purchase_price: price,
          wear_count: 0,
          image_path: savedImagePath || undefined,
          embedding: candidateEmbedding ? JSON.stringify(candidateEmbedding) : undefined
        });
      }
      showToast('Purchased item successfully indexed into your digital wardrobe!');
    } catch (err: any) {
      alert(err.message || 'Error adding item to wardrobe');
    } finally {
      setMovingToWardrobe(false);
    }
  };

  const maxWears = (w: number) => (w > 0 ? w : 1);

  const getDecisionBadge = (decision: string) => {
    if (decision === 'BUY') {
      return {
        bg: 'bg-emerald-500 text-white shadow-emerald-500/25',
        border: 'border-emerald-400',
        text: 'text-emerald-700',
        icon: CheckCircle,
        label: 'BUY RECOMMENDED'
      };
    }
    if (decision === 'MAYBE') {
      return {
        bg: 'bg-amber-500 text-white shadow-amber-500/25',
        border: 'border-amber-400',
        text: 'text-amber-700',
        icon: AlertCircle,
        label: 'MAYBE / WAIT FOR SALE'
      };
    }
    return {
      bg: 'bg-rose-500 text-white shadow-rose-500/25',
      border: 'border-rose-400',
      text: 'text-rose-700',
      icon: XCircle,
      label: 'SKIP PURCHASE'
    };
  };

  const filteredCart = buyLaterCart.filter(item => {
    if (cartFilter === 'buy_later') return item.status === 'buy_later';
    if (cartFilter === 'buy_on_sale') return item.status === 'buy_on_sale';
    return true;
  });

  const totalCartValue = buyLaterCart.reduce((sum, it) => sum + it.price, 0);
  const totalSaleValue = buyLaterCart.reduce((sum, it) => sum + it.salePrice, 0);
  const totalPotentialSavings = totalCartValue - totalSaleValue;

  return (
    <div className="space-y-8 animate-fade-in max-w-5xl mx-auto pb-12">
      {/* Toast Alert */}
      {toastMessage && (
        <div className="fixed bottom-6 right-6 z-50 p-4 rounded-2xl bg-slate-900 text-white text-xs font-semibold shadow-2xl flex items-center gap-3 animate-fade-in border border-slate-700">
          <Sparkles className="w-4 h-4 text-amber-400 shrink-0" />
          <span>{toastMessage}</span>
          <button onClick={() => setToastMessage(null)} className="ml-2 text-slate-400 hover:text-white">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Title & Cart Access Bar */}
      <div className="bg-white rounded-3xl border border-slate-200/90 p-6 sm:p-8 shadow-xs flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-500 flex items-center justify-center">
            <ShoppingBag className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">"Should I Buy?" Decision Engine</h2>
            <p className="text-xs text-slate-500 font-medium">
              Multi-criteria analysis evaluates wardrobe gap coverage, styling matches, and cost-per-wear
            </p>
          </div>
        </div>

        {/* Buy Later / Sale Cart Access Button */}
        <button
          onClick={() => setIsCartOpen(true)}
          className="flex items-center gap-2.5 px-5 py-2.5 rounded-2xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold shadow-md shadow-slate-900/15 transition-all active:scale-95 shrink-0"
        >
          <ShoppingCart className="w-4 h-4 text-amber-400" />
          <span>Buy Later & Sale Cart</span>
          {buyLaterCart.length > 0 && (
            <span className="px-2 py-0.5 rounded-full bg-rose-500 text-white font-mono text-[10px] font-bold">
              {buyLaterCart.length}
            </span>
          )}
        </button>
      </div>

      {/* Input Source & Evaluation Card */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Left: Capture / Upload / URL Source */}
        <div className="bg-white rounded-3xl border border-slate-200/90 p-5 shadow-xs space-y-4 flex flex-col justify-between">
          {/* 3-Way Source Switcher */}
          <div className="grid grid-cols-3 gap-1.5 p-1 bg-slate-100 rounded-xl text-[11px] font-bold">
            <button
              type="button"
              onClick={() => {
                stopCamera();
                setInputMode('upload');
              }}
              className={`flex items-center justify-center gap-1.5 py-2 rounded-lg transition-all ${
                inputMode === 'upload'
                  ? 'bg-white text-emerald-700 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Upload className="w-3.5 h-3.5" />
              <span>Upload</span>
            </button>
            <button
              type="button"
              onClick={() => {
                setInputMode('camera');
                handleStartCamera();
              }}
              className={`flex items-center justify-center gap-1.5 py-2 rounded-lg transition-all ${
                inputMode === 'camera'
                  ? 'bg-white text-emerald-700 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Camera className="w-3.5 h-3.5" />
              <span>Capture</span>
            </button>
            <button
              type="button"
              onClick={() => {
                stopCamera();
                setInputMode('url');
              }}
              className={`flex items-center justify-center gap-1.5 py-2 rounded-lg transition-all ${
                inputMode === 'url'
                  ? 'bg-white text-emerald-700 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Link2 className="w-3.5 h-3.5" />
              <span>URL / Link</span>
            </button>
          </div>

          {/* Mode Body */}
          {inputMode === 'upload' && (
            <div
              onClick={() => fileInputRef.current?.click()}
              className="w-full aspect-square border-2 border-dashed border-slate-200 hover:border-emerald-400 rounded-2xl p-4 flex flex-col items-center justify-center cursor-pointer bg-slate-50 hover:bg-emerald-50/20 transition-all overflow-hidden relative text-center"
            >
              {previewUrl ? (
                <div className="relative group w-full h-full rounded-xl overflow-hidden">
                  <img src={previewUrl} alt="Candidate Preview" className="w-full h-full object-cover" />
                  <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center text-white text-xs font-semibold">
                    Change Image
                  </div>
                </div>
              ) : (
                <>
                  <div className="w-12 h-12 rounded-2xl bg-emerald-50 border border-emerald-100 flex items-center justify-center text-emerald-600 mb-2">
                    <Upload className="w-6 h-6" />
                  </div>
                  <p className="text-sm font-bold text-slate-800">Upload Garment Image</p>
                  <p className="text-xs text-slate-400 mt-0.5">Any image format supported</p>
                </>
              )}
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                onChange={handleImageUpload}
                className="hidden"
              />
            </div>
          )}

          {inputMode === 'camera' && (
            <div className="space-y-3">
              {cameraActive ? (
                <div className="space-y-2.5">
                  <div className="w-full aspect-square rounded-2xl overflow-hidden bg-slate-900 relative">
                    <video
                      ref={videoRef}
                      autoPlay
                      playsInline
                      muted
                      className="w-full h-full object-cover"
                    />
                  </div>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={handleCapturePhoto}
                      className="flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow-xs"
                    >
                      <Camera className="w-4 h-4" />
                      <span>Capture Photo</span>
                    </button>
                    <button
                      type="button"
                      onClick={stopCamera}
                      className="px-3 py-2.5 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <div className="space-y-3">
                  <div className="w-full aspect-square border-2 border-dashed border-slate-200 rounded-2xl p-4 flex flex-col items-center justify-center bg-slate-50 text-center overflow-hidden">
                    {previewUrl ? (
                      <img src={previewUrl} alt="Captured Preview" className="w-full h-full object-cover rounded-xl" />
                    ) : (
                      <>
                        <div className="w-12 h-12 rounded-2xl bg-emerald-50 border border-emerald-100 flex items-center justify-center text-emerald-600 mb-2">
                          <Camera className="w-6 h-6" />
                        </div>
                        <p className="text-xs font-semibold text-slate-700">
                          {cameraError || 'Capture a garment directly with your camera'}
                        </p>
                      </>
                    )}
                  </div>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={handleStartCamera}
                      className="flex-1 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold"
                    >
                      Open Camera
                    </button>
                    <button
                      type="button"
                      onClick={() => captureFallbackRef.current?.click()}
                      className="px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      Device Cam
                    </button>
                  </div>
                  <input
                    ref={captureFallbackRef}
                    type="file"
                    accept="image/*"
                    capture="environment"
                    onChange={handleImageUpload}
                    className="hidden"
                  />
                </div>
              )}
            </div>
          )}

          {inputMode === 'url' && (
            <div className="space-y-3">
              <div className="w-full aspect-square border-2 border-dashed border-slate-200 rounded-2xl p-3 flex flex-col items-center justify-center bg-slate-50 overflow-hidden text-center">
                {previewUrl ? (
                  <img src={previewUrl} alt="Linked Preview" className="w-full h-full object-cover rounded-xl" />
                ) : (
                  <>
                    <div className="w-12 h-12 rounded-2xl bg-emerald-50 border border-emerald-100 flex items-center justify-center text-emerald-600 mb-2">
                      <Link2 className="w-6 h-6" />
                    </div>
                    <p className="text-xs font-bold text-slate-800">Paste Image URL or Product Link</p>
                    <p className="text-[11px] text-slate-400 mt-0.5">Direct image URL or shopping product page</p>
                  </>
                )}
              </div>
              <div className="flex gap-2">
                <input
                  type="url"
                  value={imageUrlInput}
                  onChange={(e) => setImageUrlInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault();
                      handleAnalyzeUrl();
                    }
                  }}
                  placeholder="https://..."
                  className="flex-1 min-w-0 px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
                />
                <button
                  type="button"
                  onClick={handleAnalyzeUrl}
                  disabled={analyzingImage || !imageUrlInput.trim()}
                  className="px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold disabled:opacity-50 shrink-0"
                >
                  Fetch
                </button>
              </div>
            </div>
          )}

          {analyzingImage && (
            <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-100 flex items-center gap-2 text-xs text-emerald-700 animate-pulse w-full">
              <Loader2 className="w-4 h-4 animate-spin text-emerald-600" />
              <span>Scanning color, category, and style...</span>
            </div>
          )}

          {scanError && (
            <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
              {scanError}
            </div>
          )}
        </div>

        {/* Right: Auto-Detected Item & Price Check Only */}
        <div className="md:col-span-2 bg-white rounded-3xl border border-slate-200/90 p-6 sm:p-8 shadow-xs flex flex-col justify-between">
          <form onSubmit={handleAnalyzeDecision} className="space-y-6 text-xs h-full flex flex-col justify-between">
            <div className="space-y-5">
              <div>
                <h3 className="font-bold text-slate-900 text-base">AI Garment Check</h3>
                <p className="text-slate-500 text-xs mt-0.5">
                  If the photo shows a full look or multiple pieces, tell AI which item you want to buy.
                </p>
              </div>

              {/* Focus Prompt: Specify exact garment to buy */}
              <div className="space-y-2.5">
                <label className="block font-semibold text-slate-700 text-[11px] uppercase tracking-wider">
                  What do you want to buy in this image? (Optional)
                </label>
                <input
                  type="text"
                  value={focusItem}
                  onChange={(e) => {
                    const val = e.target.value;
                    setFocusItem(val);
                    const mappedCat = inferLocalCategoryFromHint(val);
                    if (mappedCat) setCategory(mappedCat);
                    if (val.trim()) setSubcategory(val.trim());
                  }}
                  placeholder="e.g. floral frock, denim jacket, white sneakers, co-ord set, black handbag"
                  className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 text-xs font-medium"
                />
                <div className="flex flex-wrap gap-1.5">
                  {FOCUS_PRESETS.map((preset) => (
                    <button
                      key={preset}
                      type="button"
                      onClick={() => {
                        setFocusItem(preset);
                        const mappedCat = inferLocalCategoryFromHint(preset);
                        if (mappedCat) setCategory(mappedCat);
                        setSubcategory(preset);
                      }}
                      className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border transition-all ${
                        focusItem.toLowerCase() === preset.toLowerCase()
                          ? 'bg-emerald-600 border-emerald-600 text-white shadow-2xs'
                          : 'bg-white border-slate-200 text-slate-600 hover:border-emerald-300 hover:text-emerald-700'
                      }`}
                    >
                      {preset}
                    </button>
                  ))}
                </div>
              </div>

              {category ? (
                <div className="p-4 rounded-2xl bg-slate-50 border border-slate-100 space-y-2.5">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">
                    {focusItem.trim() ? 'Focused Item to Evaluate' : 'Detected From Image'}
                  </span>
                  <div className="flex flex-wrap gap-2">
                    <span className="px-3 py-1 rounded-full bg-white border border-slate-200 font-bold text-slate-800 capitalize">
                      {focusItem.trim() || subcategory || category}
                    </span>
                    <span className="px-3 py-1 rounded-full bg-white border border-slate-200 font-semibold text-slate-600 capitalize">
                      {category}
                    </span>
                    {dominantColor && (
                      <span className="px-3 py-1 rounded-full bg-white border border-slate-200 font-semibold text-slate-600 capitalize">
                        {dominantColor}
                      </span>
                    )}
                    <span className="px-3 py-1 rounded-full bg-white border border-slate-200 font-semibold text-slate-600 capitalize">
                      {style}
                    </span>
                    <span className="px-3 py-1 rounded-full bg-white border border-slate-200 font-semibold text-slate-600 capitalize">
                      {occasion}
                    </span>
                  </div>
                </div>
              ) : (
                <div className="p-4 rounded-2xl bg-slate-50 border border-dashed border-slate-200 text-slate-500 text-xs">
                  Upload, capture, or paste a link on the left — and type or pick what you want to buy above if the image has multiple items.
                </div>
              )}
            </div>

            <div className="pt-2">
              <button
                type="submit"
                disabled={evaluating || analyzingImage}
                className="w-full flex items-center justify-center gap-2 py-3 px-4 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-700 hover:to-teal-700 text-white font-bold rounded-xl text-xs shadow-md shadow-emerald-500/20 transition-all active:scale-95 disabled:opacity-50"
              >
                {evaluating ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>Evaluating Wardrobe Overlap & Decision...</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4" />
                    <span>Evaluate Purchase Decision</span>
                  </>
                )}
              </button>
            </div>
          </form>
        </div>
      </div>

      {/* Decision Results Section */}
      {result && (
        <div className="space-y-6">
          {/* Main Verdict Card */}
          {(() => {
            const badge = getDecisionBadge(result.decision);
            const Icon = badge.icon;
            return (
              <div className="bg-white rounded-3xl border border-slate-200/90 p-8 shadow-sm overflow-hidden relative space-y-6">
                <div className="flex flex-col sm:flex-row items-center justify-between gap-6 pb-6 border-b border-slate-100">
                  <div className="flex items-center gap-4">
                    <div className={`w-16 h-16 rounded-2xl flex items-center justify-center shadow-xl ${badge.bg}`}>
                      <Icon className="w-9 h-9" />
                    </div>
                    <div>
                      <span className="text-[10px] font-bold uppercase tracking-widest text-slate-400">
                        AI Shopping Verdict
                      </span>
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="text-2xl font-black text-slate-900 tracking-tight">
                          {badge.label}
                        </h3>
                        {result.is_standalone_piece && (
                          <span className="px-2.5 py-1 rounded-full bg-purple-100 text-purple-700 text-[11px] font-bold">
                            Standalone / Full Set — No Pair Needed
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  {result.cost_per_wear > 0 && (
                    <div className="text-right sm:text-right text-center">
                      <span className="text-[10px] font-bold uppercase tracking-widest text-slate-400 block">
                        Cost Per Wear
                      </span>
                      <span className="text-2xl font-black text-slate-900 font-mono">
                        ₹{result.cost_per_wear} <span className="text-xs font-normal text-slate-400">/ wear</span>
                      </span>
                    </div>
                  )}
                </div>

                <div>
                  <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">
                    Decision Analysis Rationale
                  </h4>
                  <p className="text-sm font-semibold text-slate-800 leading-relaxed bg-slate-50 p-4 rounded-2xl border border-slate-100">
                    {result.reason}
                  </p>
                </div>

                {/* 3 Factor Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
                  <div className="p-4 rounded-2xl bg-slate-50 border border-slate-100">
                    <span className="text-slate-400 text-[10px] uppercase font-bold block">
                      Wardrobe Overlap
                    </span>
                    <span className="text-base font-bold text-slate-800 mt-1 block">
                      {result.similar_count} Similar Items
                    </span>
                    <p className="text-[10px] text-slate-500 mt-0.5">
                      {result.similar_count > 0 ? 'Potential closet duplication' : 'Unique addition'}
                    </p>
                  </div>

                  <div className="p-4 rounded-2xl bg-slate-50 border border-slate-100">
                    <span className="text-slate-400 text-[10px] uppercase font-bold block">
                      Closet Pairings &amp; Compliments
                    </span>
                    <span className="text-base font-bold text-emerald-600 mt-1 block">
                      {result.is_standalone_piece
                        ? `Standalone + ${result.paired_items?.length || 0} Accents`
                        : `${result.paired_items?.length || 0} Matching Items`}
                    </span>
                    <p className="text-[10px] text-slate-500 mt-0.5">
                      {result.is_standalone_piece ? 'Wears complete on its own' : 'Compatible pieces you own'}
                    </p>
                  </div>

                  <div className="p-4 rounded-2xl bg-slate-50 border border-slate-100">
                    <span className="text-slate-400 text-[10px] uppercase font-bold block">
                      Layering Compatibility
                    </span>
                    <span className="text-base font-bold text-indigo-600 mt-1 block">
                      {result.layering_items?.length || 0} Layering Piece{(result.layering_items?.length || 0) === 1 ? '' : 's'}
                    </span>
                    <p className="text-[10px] text-slate-500 mt-0.5">
                      Jackets, knitwear &amp; base layers
                    </p>
                  </div>
                </div>

                {/* Existing Wardrobe Pairings & Layering Visual Grids */}
                {[
                  { title: 'Pairs & Compliments With (Your Closet)', items: result.paired_items || [], tone: 'bg-emerald-50/50 border-emerald-100' },
                  { title: 'Layering Options (Your Closet)', items: result.layering_items || [], tone: 'bg-indigo-50/50 border-indigo-100' }
                ].map((group) =>
                  group.items.length > 0 ? (
                    <div key={group.title} className="space-y-2.5">
                      <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                        {group.title} ({group.items.length})
                      </h4>
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                        {group.items.map((wItem) => {
                          const wImg = wItem.image_path
                            ? `${API_BASE}/${wItem.image_path.replace(/^\.?\//, '')}`
                            : undefined;
                          return (
                            <div
                              key={wItem.id}
                              className={`p-2.5 rounded-2xl border flex items-center gap-2.5 text-xs ${group.tone}`}
                            >
                              <div className="w-11 h-11 rounded-xl bg-white border border-slate-200 overflow-hidden flex items-center justify-center shrink-0">
                                {wImg ? (
                                  <img src={wImg} alt={wItem.category} className="w-full h-full object-cover" />
                                ) : (
                                  <Shirt className="w-4 h-4 text-slate-300" />
                                )}
                              </div>
                              <div className="min-w-0">
                                <p className="font-bold text-slate-900 truncate">
                                  {wItem.subcategory || wItem.category}
                                </p>
                                <p className="text-[10px] text-slate-500 capitalize truncate">
                                  {wItem.category} · {wItem.dominant_color}
                                </p>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  ) : null
                )}

                {/* Cart & Purchase Action Strip */}
                <div className="pt-6 border-t border-slate-100 flex flex-col sm:flex-row items-center justify-between gap-3">
                  <div className="flex flex-wrap items-center gap-2.5 w-full sm:w-auto">
                    <button
                      type="button"
                      onClick={() => handleAddToCart('buy_later')}
                      className="flex-1 sm:flex-initial flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl font-bold text-xs bg-slate-900 hover:bg-slate-800 text-white shadow-sm transition-all active:scale-95"
                    >
                      <Clock className="w-4 h-4 text-amber-400" />
                      <span>Save to Buy Later Cart</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => handleAddToCart('buy_on_sale')}
                      className="flex-1 sm:flex-initial flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl font-bold text-xs bg-amber-500 hover:bg-amber-600 text-white shadow-sm transition-all active:scale-95"
                    >
                      <Tag className="w-4 h-4" />
                      <span>{price > 0 ? `Track on Sale (₹${Math.round(price * 0.75)})` : 'Track on Sale'}</span>
                    </button>
                  </div>

                  <button
                    type="button"
                    onClick={handleDirectMoveToWardrobe}
                    disabled={movingToWardrobe}
                    className="w-full sm:w-auto flex items-center justify-center gap-2 px-6 py-2.5 rounded-xl font-bold text-xs bg-emerald-600 hover:bg-emerald-700 text-white shadow-md shadow-emerald-600/20 transition-all active:scale-95 disabled:opacity-50"
                  >
                    <CheckCircle className="w-4 h-4" />
                    <span>{movingToWardrobe ? 'Adding...' : 'I Bought This! Add to Wardrobe'}</span>
                  </button>
                </div>
              </div>
            );
          })()}

          {/* Cost-Per-Wear Milestone Simulation Table */}
          {cpwData && (
            <div className="bg-white rounded-3xl border border-slate-200/90 p-8 shadow-xs">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <TrendingDown className="w-5 h-5 text-emerald-600" />
                  <h3 className="font-bold text-slate-900 text-base">Cost-Per-Wear Amortization Curve</h3>
                </div>
                <span className="text-xs font-semibold text-emerald-700 bg-emerald-50 px-3 py-1 rounded-full border border-emerald-200">
                  {cpwData.verdict}
                </span>
              </div>
              <p className="text-xs text-slate-500 mb-6">
                Watch your investment become more sustainable as wear count increases over time.
              </p>

              <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-7 gap-3">
                {cpwData.milestones.map((m, idx) => (
                  <div
                    key={idx}
                    className={`p-3.5 rounded-2xl border text-center ${
                      m.wears === expectedWears
                        ? 'bg-emerald-50 border-emerald-300 ring-2 ring-emerald-500/20'
                        : 'bg-slate-50 border-slate-100'
                    }`}
                  >
                    <span className="text-[10px] font-bold text-slate-400 block uppercase">
                      {m.wears} Wears
                    </span>
                    <span className="text-sm font-black text-slate-800 font-mono mt-1 block">
                      ₹{m.cost_per_wear}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Cart Modal / Drawer */}
      {isCartOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in overflow-y-auto">
          <div className="bg-white rounded-3xl max-w-3xl w-full border border-slate-200 shadow-2xl overflow-hidden my-8">
            {/* Header */}
            <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
                  <ShoppingCart className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="font-bold text-slate-900 text-base">Buy Later & Sale Watchlist</h3>
                  <p className="text-[11px] text-slate-500">Items saved to purchase during sales or later</p>
                </div>
              </div>
              <button
                onClick={() => setIsCartOpen(false)}
                className="p-2 rounded-full text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Filter Tabs */}
            <div className="px-6 pt-4 flex items-center justify-between gap-2 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setCartFilter('all')}
                  className={`pb-3 text-xs font-bold border-b-2 transition-all ${
                    cartFilter === 'all'
                      ? 'border-slate-900 text-slate-900'
                      : 'border-transparent text-slate-400 hover:text-slate-600'
                  }`}
                >
                  All Items ({buyLaterCart.length})
                </button>
                <button
                  onClick={() => setCartFilter('buy_later')}
                  className={`pb-3 text-xs font-bold border-b-2 transition-all ${
                    cartFilter === 'buy_later'
                      ? 'border-amber-500 text-amber-600'
                      : 'border-transparent text-slate-400 hover:text-slate-600'
                  }`}
                >
                  Buy Later ({buyLaterCart.filter(i => i.status === 'buy_later').length})
                </button>
                <button
                  onClick={() => setCartFilter('buy_on_sale')}
                  className={`pb-3 text-xs font-bold border-b-2 transition-all ${
                    cartFilter === 'buy_on_sale'
                      ? 'border-rose-500 text-rose-600'
                      : 'border-transparent text-slate-400 hover:text-slate-600'
                  }`}
                >
                  Watch for Sale ({buyLaterCart.filter(i => i.status === 'buy_on_sale').length})
                </button>
              </div>

              {buyLaterCart.length > 0 && (
                <button
                  onClick={() => {
                    setBuyLaterCart([]);
                    showToast('Cart cleared.');
                  }}
                  className="pb-3 text-[11px] font-semibold text-slate-400 hover:text-rose-600"
                >
                  Clear All
                </button>
              )}
            </div>

            {/* Item List */}
            <div className="p-6 max-h-[60vh] overflow-y-auto space-y-4">
              {filteredCart.length > 0 ? (
                filteredCart.map((item) => (
                  <div
                    key={item.id}
                    className="p-4 rounded-2xl border border-slate-100 bg-slate-50/60 hover:bg-slate-50 transition-all flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4"
                  >
                    <div className="flex items-center gap-3.5">
                      <div className="w-14 h-14 rounded-xl bg-white border border-slate-200 overflow-hidden flex items-center justify-center shrink-0">
                        {item.previewUrl ? (
                          <img src={item.previewUrl} alt={item.subcategory} className="w-full h-full object-cover" />
                        ) : (
                          <Shirt className="w-6 h-6 text-slate-300" />
                        )}
                      </div>

                      <div className="space-y-0.5">
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-slate-900 text-sm">{item.subcategory}</span>
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold uppercase ${
                            item.status === 'buy_on_sale'
                              ? 'bg-rose-100 text-rose-700'
                              : 'bg-amber-100 text-amber-700'
                          }`}>
                            {item.status === 'buy_on_sale' ? 'Watch on Sale' : 'Buy Later'}
                          </span>
                        </div>
                        <p className="text-[11px] text-slate-500 capitalize">
                          {item.dominantColor} · {item.category} · {item.style}
                        </p>
                        {item.price > 0 && (
                          <p className="text-[10px] text-slate-400 font-mono">
                            Est. CPW: ₹{item.costPerWear}/w ({item.expectedWears} wears)
                          </p>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center justify-between sm:justify-end gap-4 w-full sm:w-auto pt-2 sm:pt-0 border-t sm:border-0 border-slate-200">
                      {item.price > 0 && (
                        <div className="text-left sm:text-right">
                          <div className="flex items-baseline gap-1.5">
                            <span className="font-black text-slate-900 font-mono text-sm">
                              ₹{item.status === 'buy_on_sale' ? item.salePrice : item.price}
                            </span>
                            {item.status === 'buy_on_sale' && (
                              <span className="text-[10px] line-through text-slate-400 font-mono">
                                ₹{item.price}
                              </span>
                            )}
                          </div>
                          {item.status === 'buy_on_sale' && (
                            <span className="text-[9px] font-bold text-emerald-600 block">
                              Target 25% Off
                            </span>
                          )}
                        </div>
                      )}

                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => handleConvertCartItemToWardrobe(item)}
                          disabled={movingToWardrobe}
                          className="px-3 py-1.5 rounded-xl font-bold text-[11px] bg-emerald-600 hover:bg-emerald-700 text-white shadow-xs transition-all active:scale-95 disabled:opacity-50"
                        >
                          I Bought This
                        </button>
                        <button
                          onClick={() => handleRemoveFromCart(item.id)}
                          title="Remove item"
                          className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  </div>
                ))
              ) : (
                <div className="py-12 text-center text-slate-400 text-xs space-y-2">
                  <ShoppingCart className="w-10 h-10 text-slate-300 mx-auto" />
                  <p className="font-bold text-slate-600">Your Buy Later & Sale Cart is empty</p>
                  <p className="text-[11px]">
                    Evaluate prospective clothes on this page and click "Save to Buy Later" or "Track on Sale" to add them here.
                  </p>
                </div>
              )}
            </div>

            {/* Footer Summary */}
            {buyLaterCart.length > 0 && (
              <div className="px-6 py-4 bg-slate-50 border-t border-slate-100 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs">
                <div className="flex items-center gap-4 text-slate-600 font-medium">
                  <span>Total Cart Items: <strong className="text-slate-900">{buyLaterCart.length}</strong></span>
                  <span>Total Value: <strong className="font-mono text-slate-900">₹{totalCartValue}</strong></span>
                  {totalPotentialSavings > 0 && (
                    <span className="text-emerald-700 font-semibold bg-emerald-50 px-2 py-0.5 rounded">
                      Sale Savings: ₹{totalPotentialSavings}
                    </span>
                  )}
                </div>
                <button
                  onClick={() => setIsCartOpen(false)}
                  className="px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs"
                >
                  Close Cart
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
