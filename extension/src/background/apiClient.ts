import type { AnalyzeRequest, AnalyzeResponse, AnalyzeParagraphsRequest, AnalyzeParagraphsResponse, ParagraphResult } from '../shared/types';
import { API_URL } from '../shared/constants';

export async function analyzeText(text: string): Promise<string[]> {
  try {
    const request: AnalyzeRequest = { text };
    const response = await fetch(`${API_URL}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    });

    if (!response.ok) throw new Error(`API error: ${response.status}`);
    const data: AnalyzeResponse = await response.json();
    return data.keywords;
  } catch (error) {
    console.error('[Keyword Highlighter] Failed to analyze text:', error);
    return [];
  }
}

export async function analyzeParagraphs(
  paragraphs: { id: string; text: string }[]
): Promise<ParagraphResult[]> {
  try {
    const request: AnalyzeParagraphsRequest = { paragraphs };
    const response = await fetch(`${API_URL}/analyze/paragraphs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    });

    if (!response.ok) throw new Error(`API error: ${response.status}`);
    const data: AnalyzeParagraphsResponse = await response.json();
    return data.paragraphs;
  } catch (error) {
    console.error('[Keyword Highlighter] Failed to analyze paragraphs:', error);
    return [];
  }
}
