import { NextRequest, NextResponse } from 'next/server';
import { recognizeFood } from '@/lib/openai';
import { searchNutrition, extractCalories, getFallbackCalories } from '@/lib/nutrition';
import { AnalysisResult, FoodItem } from '@/types';

export const runtime = 'edge';
export const maxDuration = 30;

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { imageBase64 } = body;

    if (!imageBase64) {
      return NextResponse.json(
        { error: 'Missing image data' },
        { status: 400 }
      );
    }

    // Validate image size (limit base64 string length)
    if (imageBase64.length > 10_000_000) {
      return NextResponse.json(
        { error: 'Image too large. Please use a smaller image.' },
        { status: 413 }
      );
    }

    // Step 1: Recognize food from image
    const recognitionResult = await recognizeFood(imageBase64);
    
    if (!recognitionResult.foods || recognitionResult.foods.length === 0) {
      return NextResponse.json(
        { error: 'Could not identify food in the image. Please try a clearer photo.' },
        { status: 400 }
      );
    }

    // Step 2: Get nutrition data for each food item
    const foodItems: FoodItem[] = [];
    let totalCalories = 0;
    const assumptions: string[] = [];

    for (const food of recognitionResult.foods) {
      const name = food.name.trim();
      const confidence = food.confidence;
      
      let calories: number | null = null;
      let servingSize = food.portion;
      
      try {
        // Try nutrition API first
        const nutritionData = await searchNutrition(name);
        
        if (nutritionData) {
          calories = extractCalories(nutritionData);
          if (calories) {
            const apiServing = nutritionData.servingSize 
              ? `${nutritionData.servingSize} ${nutritionData.servingSizeUnit || 'g'}`
              : undefined;
            servingSize = servingSize || apiServing;
            if (apiServing) {
              assumptions.push(`Using ${name} data from nutrition database (serving: ${apiServing})`);
            }
          }
        }
        
        // Fallback if API failed
        if (!calories) {
          const fallback = getFallbackCalories(name);
          if (fallback) {
            calories = fallback.calories;
            servingSize = servingSize || fallback.serving;
            assumptions.push(`Using estimated calories for ${name} from reference data`);
          } else {
            // Estimate based on similar foods (rough estimate)
            calories = 150; // Conservative estimate
            assumptions.push(`Using estimated calories for ${name} (general food item)`);
          }
        }
        
        foodItems.push({
          name,
          calories: calories,
          confidence: confidence,
          servingSize: servingSize || 'standard serving',
        });
        
        totalCalories += calories;
      } catch (error) {
        console.error(`Error processing ${name}:`, error);
        // Add with estimated calories even if there was an error
        const estimatedCalories = 150;
        foodItems.push({
          name,
          calories: estimatedCalories,
          confidence: confidence * 0.8, // Reduce confidence for fallback
          servingSize: 'estimated serving',
        });
        totalCalories += estimatedCalories;
        assumptions.push(`Using estimated calories for ${name} due to data unavailability`);
      }
    }

    const result: AnalysisResult = {
      items: foodItems,
      totalCalories,
      assumptions: [
        ...assumptions,
        'Calorie estimates may vary based on actual portion sizes and preparation methods.',
      ],
    };

    return NextResponse.json(result);
  } catch (error) {
    console.error('Analysis error:', error);
    return NextResponse.json(
      { error: 'Failed to analyze image. Please try again.' },
      { status: 500 }
    );
  }
}