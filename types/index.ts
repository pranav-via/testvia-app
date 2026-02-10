export interface FoodItem {
  name: string;
  calories: number;
  confidence: number;
  servingSize?: string;
}

export interface AnalysisResult {
  items: FoodItem[];
  totalCalories: number;
  assumptions: string[];
}

export interface AnalyzeRequest {
  imageBase64: string;
}

export interface ErrorResponse {
  error: string;
  details?: string;
}

export interface OpenAIResponse {
  choices: Array<{
    message: {
      content: string;
    };
  }>;
}

export interface NutritionData {
  description: string;
  foodNutrients: Array<{
    nutrientName: string;
    unitName: string;
    value: number;
  }>;
  servingSize?: number;
  servingSizeUnit?: string;
}