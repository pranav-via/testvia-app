// Shared types for the coding learning app

export interface Project {
  id: string;
  name: string;
  createdAt: string;
  updatedAt: string;
  files: FileRef[];
}

export interface FileRef {
  id: string;
  path: string;
  language: 'javascript' | 'python' | 'typescript' | 'html' | 'css' | 'json';
  title: string;
}

export interface FileContent {
  ref: FileRef;
  content: string;
}

export interface RunResult {
  success: boolean;
  output: string;
  error?: string;
  executionTime: number;
}

export interface EditorSettings {
  fontSize: number;
  theme: 'dark' | 'light';
  tabSize: number;
  wordWrap: boolean;
}

export type RootStackParamList = {
  Projects: undefined;
  Editor: { projectId: string; fileId?: string };
  Run: { projectId: string; fileId: string; code: string; language: string };
  Settings: undefined;
};

export type MainTabParamList = {
  Projects: undefined;
  Editor: { projectId: string; fileId?: string };
  Run: { projectId: string; fileId: string; code: string; language: string };
  Settings: undefined;
};