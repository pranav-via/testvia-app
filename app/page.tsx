'use client';

import { useState, useRef } from 'react';
import { Camera, CameraOff, Upload, RefreshCw, AlertCircle, CheckCircle, Info, Zap } from 'lucide-react';
import { AnalysisResult } from '@/types';

export default function Home() {
  const [image, setImage] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cameraActive, setCameraActive] = useState(false);
  const [showAssumptions, setShowAssumptions] = useState(false);
  
  const fileInputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    // Validate file type
    if (!file.type.startsWith('image/')) {
      setError('Please select an image file');
      return;
    }

    // Validate file size (max 10MB)
    if (file.size > 10 * 1024 * 1024) {
      setError('Image too large. Please use an image smaller than 10MB.');
      return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
      setImage(e.target?.result as string);
      setError(null);
      setResult(null);
    };
    reader.readAsDataURL(file);
  };

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } }
      });
      
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
        setCameraActive(true);
      }
    } catch (err) {
      console.error('Camera error:', err);
      setError('Unable to access camera. Please check permissions or use photo upload instead.');
    }
  };

  const stopCamera = () => {
    const stream = videoRef.current?.srcObject as MediaStream;
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setCameraActive(false);
  };

  const capturePhoto = () => {
    if (!videoRef.current || !canvasRef.current) return;

    const canvas = canvasRef.current;
    const video = videoRef.current;

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.drawImage(video, 0, 0);
    
    const imageData = canvas.toDataURL('image/jpeg', 0.8);
    setImage(imageData);
    setResult(null);
    setError(null);
    stopCamera();
  };

  const analyzeImage = async () => {
    if (!image) return;

    setLoading(true);
    setError(null);

    try {
      // Compress image if too large
      const compressedImage = await compressImage(image);

      const response = await fetch('/api/analyze', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ imageBase64: compressedImage }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Failed to analyze image');
      }

      setResult(data);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'An error occurred';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const compressImage = async (dataUrl: string, maxSizeKB = 500): Promise<string> => {
    return new Promise((resolve) => {
      const img = new Image();
      img.src = dataUrl;
      
      img.onload = () => {
        const canvas = document.createElement('canvas');
        let width = img.width;
        let height = img.height;
        const maxDimension = 1024;

        if (width > maxDimension || height > maxDimension) {
          if (width > height) {
            height = (height / width) * maxDimension;
            width = maxDimension;
          } else {
            width = (width / height) * maxDimension;
            height = maxDimension;
          }
        }

        canvas.width = width;
        canvas.height = height;

        const ctx = canvas.getContext('2d');
        if (!ctx) {
          resolve(dataUrl);
          return;
        }

        ctx.drawImage(img, 0, 0, width, height);

        let quality = 0.8;
        let resultData = canvas.toDataURL('image/jpeg', quality);

        while (resultData.length > maxSizeKB * 1024 && quality > 0.1) {
          quality -= 0.1;
          resultData = canvas.toDataURL('image/jpeg', quality);
        }

        resolve(resultData);
      };

      img.onerror = () => resolve(dataUrl);
    });
  };

  const resetApp = () => {
    setImage(null);
    setResult(null);
    setError(null);
    setShowAssumptions(false);
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'text-green-600';
    if (confidence >= 0.6) return 'text-yellow-600';
    return 'text-orange-600';
  };

  const getConfidenceLabel = (confidence: number) => {
    if (confidence >= 0.8) return 'High';
    if (confidence >= 0.6) return 'Medium';
    return 'Low';
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      {/* Header */}
      <header className="bg-white border-b border-gray-100 sticky top-0 z-50">
        <div className="max-w-2xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="bg-primary-500 text-white p-2 rounded-xl">
              <Zap className="w-6 h-6" />
            </div>
            <h1 className="text-xl font-bold text-gray-900">FoodCal</h1>
          </div>
          <div className="text-sm text-gray-500">
            Calorie Scanner
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-2xl mx-auto p-4 pb-24">
        {/* Error Alert */}
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-medium text-red-900">Error</p>
              <p className="text-sm text-red-700 mt-1">{error}</p>
            </div>
          </div>
        )}

        {/* Camera View */}
        {cameraActive && (
          <div className="mb-6 relative">
            <div className="relative bg-black rounded-2xl overflow-hidden aspect-[4/3]">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                className="w-full h-full object-cover"
              />
              <canvas ref={canvasRef} className="hidden" />
              
              {/* Camera overlay */}
              <div className="absolute inset-0 pointer-events-none">
                <div className="absolute inset-4 border-2 border-white/50 rounded-xl">
                  <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2">
                    <div className="w-16 h-16 border-2 border-white/80 rounded-full flex items-center justify-center">
                      <div className="w-1 h-1 bg-white rounded-full" />
                    </div>
                  </div>
                </div>
              </div>
            </div>
            
            <div className="flex justify-center gap-4 mt-4">
              <button
                onClick={capturePhoto}
                className="flex items-center gap-2 bg-white hover:bg-gray-50 text-gray-900 font-semibold py-3 px-8 rounded-xl shadow-lg transition-all active:scale-95"
              >
                <div className="bg-primary-500 w-12 h-12 rounded-full flex items-center justify-center">
                  <div className="w-10 h-10 bg-white rounded-full" />
                </div>
                Capture
              </button>
              <button
                onClick={stopCamera}
                className="flex items-center gap-2 bg-red-500 hover:bg-red-600 text-white font-semibold py-3 px-6 rounded-xl transition-all active:scale-95"
              >
                <CameraOff className="w-5 h-5" />
                Cancel
              </button>
            </div>
          </div>
        )}

        {/* Image Preview & Capture Buttons */}
        {!cameraActive && !result && (
          <div className="space-y-4">
            {image ? (
              <div className="card space-y-4">
                <div className="relative">
                  <img
                    src={image}
                    alt="Preview"
                    className="w-full rounded-xl max-h-96 object-contain bg-gray-50"
                  />
                  <button
                    onClick={resetApp}
                    className="absolute top-2 right-2 bg-white hover:bg-gray-100 text-gray-700 p-2 rounded-lg shadow-lg transition-all"
                  >
                    <RefreshCw className="w-5 h-5" />
                  </button>
                </div>
                
                <button
                  onClick={analyzeImage}
                  disabled={loading}
                  className="btn-primary w-full text-lg"
                >
                  {loading ? (
                    <>
                      <div className="spinner w-5 h-5 border-2 border-white/30 border-t-white rounded-full mr-2" />
                      Analyzing Food...
                    </>
                  ) : (
                    <>
                      <Zap className="w-5 h-5 mr-2" />
                      Analyze Food
                    </>
                  )}
                </button>
              </div>
            ) : (
              <div className="card space-y-4">
                <div className="text-center py-12">
                  <div className="bg-primary-100 w-20 h-20 rounded-full flex items-center justify-center mx-auto mb-4">
                    <Camera className="w-10 h-10 text-primary-600" />
                  </div>
                  <h2 className="text-xl font-bold text-gray-900 mb-2">Take a Photo of Food</h2>
                  <p className="text-gray-600 max-w mx-auto">
                    Capture or upload a photo of your meal to get calorie estimates
                  </p>
                </div>
                
                <div className="flex flex-col sm:flex-row gap-3">
                  <button
                    onClick={startCamera}
                    className="btn-primary flex-1 flex items-center justify-center gap-2"
                  >
                    <Camera className="w-5 h-5" />
                    Take Photo
                  </button>
                  
                  <button
                    onClick={() => fileInputRef.current?.click()}
                    className="btn-secondary flex-1 flex items-center justify-center gap-2"
                  >
                    <Upload className="w-5 h-5" />
                    Upload Photo
                  </button>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handleFileUpload}
                    className="hidden"
                    capture="environment"
                  />
                </div>
              </div>
            )}
          </div>
        )}

        {/* Results Display */}
        {result && !loading && (
          <div className="card space-y-6">
            {/* Image Review */}
            <div className="relative">
              <img
                src={image || ''}
                alt="Analyzed food"
                className="w-full rounded-xl max-h-64 object-contain bg-gray-50"
              />
            </div>

            {/* Total Calories */}
            <div className="text-center py-6 bg-gradient-to-br from-primary-50 to-primary-100 rounded-xl">
              <div className="flex items-center justify-center gap-2 text-primary-600 mb-2">
                <CheckCircle className="w-5 h-5" />
                <span className="font-semibold">Estimated Total</span>
              </div>
              <div className="text-5xl font-bold text-gray-900">
                {Math.round(result.totalCalories)}
              </div>
              <div className="text-xl text-gray-600 mt-1">calories</div>
            </div>

            {/* Food Items */}
            <div className="space-y-3">
              <h3 className="font-semibold text-gray-900 flex items-center gap-2">
                <Info className="w-4 h-4" />
                Identified Items
              </h3>
              <div className="space-y-2">
                {result.items.map((item, index) => (
                  <div
                    key={index}
                    className="flex items-center justify-between p-4 bg-gray-50 rounded-xl"
                  >
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-gray-900 truncate">{item.name}</p>
                      <p className="text-sm text-gray-500">
                        {item.servingSize}
                      </p>
                    </div>
                    <div className="flex flex-col items-end ml-4">
                      <span className="text-lg font-bold text-gray-900">
                        {Math.round(item.calories)}
                      </span>
                      <span className="text-xs text-gray-500">cal</span>
                    </div>
                    <div className={`ml-4 flex flex-col items-center ${getConfidenceColor(item.confidence)}`}>
                      <span className="text-xs font-medium">
                        {Math.round(item.confidence * 100)}%
                      </span>
                      <span className="text-[10px] uppercase">
                        {getConfidenceLabel(item.confidence)}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Assumptions */}
            {result.assumptions && result.assumptions.length > 0 && (
              <div className="space-y-2">
                <button
                  onClick={() => setShowAssumptions(!showAssumptions)}
                  className="text-sm font-medium text-primary-600 hover:text-primary-700 flex items-center gap-1"
                >
                  <Info className="w-4 h-4" />
                  {showAssumptions ? 'Hide' : 'View'} Assumptions
                </button>
                {showAssumptions && (
                  <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl">
                    <div className="flex gap-2 mb-3">
                      <AlertCircle className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" />
                      <p className="text-sm font-medium text-amber-900">
                        Important Notes
                      </p>
                    </div>
                    <ul className="space-y-2">
                      {result.assumptions.map((assumption, index) => (
                        <li key={index} className="text-sm text-amber-800">
                          {assumption}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}

            {/* Action Buttons */}
            <div className="flex gap-3 pt-4">
              <button
                onClick={resetApp}
                className="btn-primary flex-1 flex items-center justify-center gap-2"
              >
                <RefreshCw className="w-5 h-5" />
                New Photo
              </button>
            </div>
          </div>
        )}

        {/* Loading Animation */}
        {loading && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl p-8 max-w-sm w-full text-center">
              <div className="spinner w-16 h-16 border-4 border-primary-200 border-t-primary-600 rounded-full mx-auto mb-4" />
              <h3 className="text-xl font-bold text-gray-900 mb-2">Analyzing Food...</h3>
              <p className="text-gray-600">
                Our AI is identifying your food and calculating calories
              </p>
              <div className="mt-6 flex items-center justify-center gap-2 text-sm text-gray-500">
                <div className="w-2 h-2 bg-primary-500 rounded-full pulse-gentle" />
                <span>Processing image</span>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* Footer Disclaimer */}
      <footer className="bg-white border-t border-gray-100 py-4 px-4">
        <div className="max-w-2xl mx-auto text-center text-sm text-gray-500">
          Calories are estimates. Actual values may vary by portion size, preparation,
          and specific ingredients. Not for medical use.
        </div>
      </footer>
    </div>
  );
}