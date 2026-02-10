import { NutritionData } from '@/types';

interface NutritionSearchResult {
  foods?: Array<{
    fdcId: number;
    description: string;
    brandOwner?: string;
  }>;
}

interface NutritionItem extends NutritionData {
  fdcId: number;
}

// Using USDA FoodData Central API (most reliable free option)
export async function searchNutrition(query: string): Promise<NutritionData | null> {
  const apiKey = process.env.NUTRITION_API_KEY;
  const apiUrl = process.env.NUTRITION_API_URL || 'https://api.nal.usda.gov/fdc/v1';

  if (!apiKey) {
    throw new Error('NUTRITION_API_KEY not configured');
  }

  try {
    // Clean up the query
    const cleanQuery = query.replace(/\d+(g|oz|cup|slice|piece|serving)/gi, '').trim();
    
    // Search for the food
    const searchResponse = await fetch(
      `${apiUrl}/foods/search?api_key=${apiKey}&query=${encodeURIComponent(cleanQuery)}&pageSize=1&dataType=Branded,SR%20Legacy`
    );
    
    if (!searchResponse.ok) {
      console.error('Nutrition API search failed:', searchResponse.statusText);
      return null;
    }

    const searchData: NutritionSearchResult = await searchResponse.json();
    
    if (!searchData.foods || searchData.foods.length === 0) {
      console.log('No nutrition data found for:', query);
      return null;
    }

    // Get detailed nutrition info
    const fdcId = searchData.foods[0].fdcId;
    const detailResponse = await fetch(
      `${apiUrl}/food/${fdcId}?api_key=${apiKey}& nutrients=true`
    );

    if (!detailResponse.ok) {
      console.error('Nutrition API detail failed:', detailResponse.statusText);
      return null;
    }

    const detailData: NutritionItem = await detailResponse.json();
    
    return detailData;
  } catch (error) {
    console.error('Nutrition API error:', error);
    return null;
  }
}

export function extractCalories(nutritionData: NutritionData): number | null {
  const energy = nutritionData.foodNutrients.find(
    n => n.nutrientName.toLowerCase().includes('energy') || 
         n.nutrientName.toLowerCase().includes('calories')
  );
  
  return energy?.value || null;
}

// Fallback nutrition database for common foods when API fails
const FALLBACK_NUTRITION: Record<string, { calories: number; serving: string }> = {
  'apple': { calories: 95, serving: '1 medium' },
  'banana': { calories: 105, serving: '1 medium' },
  'egg': { calories: 78, serving: '1 large' },
  'slice of bread': { calories: 79, serving: '1 slice' },
  'chicken breast': { calories: 165, serving: '100g' },
  'rice': { calories: 130, serving: '1 cup cooked' },
  'pasta': { calories: 220, serving: '1 cup cooked' },
  'salad': { calories: 45, serving: '1 cup' },
  'orange': { calories: 62, serving: '1 medium' },
  'potato': { calories: 161, serving: '1 medium' },
  'pizza': { calories: 285, serving: '1 slice' },
  'burger': { calories: 354, serving: '1 patty' },
  'sandwich': { calories: 250, serving: '1 sandwich' },
  'soup': { calories: 150, serving: '1 cup' },
  'yogurt': { calories: 149, serving: '1 cup' },
};

export function getFallbackCalories(foodName: string): { calories: number; serving: string } | null {
  const lowerName = foodName.toLowerCase();
  
  for (const [key, value] of Object.entries(FALLBACK_NUTRITION)) {
    if (lowerName.includes(key)) {
      return value;
    }
  }
  
  return null;
}