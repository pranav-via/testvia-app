import OpenAI from 'openai';

const openai = new OpenAI({
  apiKey: process.env.OPENAI_API_KEY,
});

const FOOD_RECOGNITION_PROMPT = `You are a food recognition expert. Analyze this food image and provide a JSON response with the following structure:
{
  "foods": [
    {
      "name": "food item name (specific and detailed)",
      "confidence": 0.0-1.0,
      "portion": "estimated portion size (e.g., '1 cup', '100g', '1 medium piece')"
    }
  ]
}

Focus on identifying each distinct food item in the image. Be specific about ingredients and preparation method (e.g., "grilled chicken breast", "cooked brown rice", "fresh garden salad"). Return ONLY the JSON, no additional text.`;

export async function recognizeFood(imageBase64: string): Promise<{
  foods: Array<{ name: string; confidence: number; portion: string }>;
}> {
  try {
    // Extract base64 data if it includes the data URI prefix
    const imageData = imageBase64.startsWith('data:') ? imageBase64 : `data:image/jpeg;base64,${imageBase64}`;
    
    const response = await openai.chat.completions.create({
      model: "gpt-4o",
      messages: [
        {
          作用: "user",
          content: [
            { type: "text", text: FOOD_RECOGNITION_PROMPT },
            { type: "image_url", image_url: { url: imageData } }
          ]
        }
      ],
      max_tokens: 1000,
      temperature: 0.3,
    });

    const content = response.choices[0]?.message?.content || '{"foods":[]}';
    const parsed = JSON.parse(content);
    
    return parsed;
  } catch (error) {
    console.error('OpenAI API error:', error);
    throw new Error('Failed to analyze food image');
  }
}