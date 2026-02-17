import AsyncStorage from '@react-native-async-storage/async-storage';
import * as FileSystem from 'expo-file-system';
import { Project, FileRef, FileContent } from '../types';

const PROJECTS_KEY = '@codelearn_projects';
const PROJECTS_DIR = `${FileSystem.documentDirectory}projects/`;

// Initialize projects directory
async function ensureProjectsDir(): Promise<void> {
  const dirInfo = await FileSystem.getInfoAsync(PROJECTS_DIR);
  if (!dirInfo.exists) {
    await FileSystem.makeDirectoryAsync(PROJECTS_DIR, { intermediates: true });
  }
}

// Generate unique ID
function generateId(): string {
  return `${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
}

// Save projects metadata to AsyncStorage
async function saveProjectsMetadata(projects: Project[]): Promise<void> {
  await AsyncStorage.setItem(PROJECTS_KEY, JSON.stringify(projects));
}

// Load projects metadata from AsyncStorage
export async function loadProjects(): Promise<Project[]> {
  try {
    const data = await AsyncStorage.getItem(PROJECTS_KEY);
    return data ? JSON.parse(data) : [];
  } catch (error) {
    console.error('Failed to load projects:', error);
    return [];
  }
}

// Create a new project
export async function createProject(name: string): Promise<Project> {
  await ensureProjectsDir();
  
  const projects = await loadProjects();
  const projectId = generateId();
  const now = new Date().toISOString();
  
  // Create default main.js file
  const defaultFileId = generateId();
  const defaultFile: FileRef = {
    id: defaultFileId,
    path: `main.js`,
    language: 'javascript',
    title: 'main.js',
  };
  
  const project: Project = {
    id: projectId,
    name,
    createdAt: now,
    updatedAt: now,
    files: [defaultFile],
  };
  
  projects.push(project);
  await saveProjectsMetadata(projects);
  
  // Create project directory and default file
  const projectDir = `${PROJECTS_DIR}${projectId}/`;
  await FileSystem.makeDirectoryAsync(projectDir, { intermediates: true });
  await FileSystem.writeAsStringAsync(
    `${projectDir}main.js`,
    `// Welcome to CodeLearn!\n// Start coding here\n\nconsole.log("Hello, World!");\n\nfunction greet(name) {\n  return `Hello, ${name}!`;\n}\n\nconsole.log(greet("CodeLearn"));`
  );
  
  return project;
}

// Delete a project
export async function deleteProject(projectId: string): Promise<void> {
  const projects = await loadProjects();
  const filtered = projects.filter(p => p.id !== projectId);
  await saveProjectsMetadata(filtered);
  
  // Delete project directory
  const projectDir = `${PROJECTS_DIR}${projectId}/`;
  try {
    await FileSystem.deleteAsync(projectDir, { idempotent: true });
  } catch (error) {
    console.error('Failed to delete project directory:', error);
  }
}

// Rename a project
export async function renameProject(projectId: string, newName: string): Promise<void> {
  const projects = await loadProjects();
  const project = projects.find(p => p.id === projectId);
  if (project) {
    project.name = newName;
    project.updatedAt = new Date().toISOString();
    await saveProjectsMetadata(projects);
  }
}

// Get a specific project
export async function getProject(projectId: string): Promise<Project | null> {
  const projects = await loadProjects();
  return projects.find(p => p.id === projectId) || null;
}

// Read file content
export async function readFile(projectId: string, fileRef: FileRef): Promise<string> {
  const filePath = `${PROJECTS_DIR}${projectId}/${fileRef.path}`;
  try {
    return await FileSystem.readAsStringAsync(filePath);
  } catch (error) {
    console.error('Failed to read file:', error);
    return '';
  }
}

// Write file content
export async function writeFile(projectId: string, fileRef: FileRef, content: string): Promise<void> {
  const filePath = `${PROJECTS_DIR}${projectId}/${fileRef.path}`;
  await FileSystem.writeAsStringAsync(filePath, content);
  
  // Update project timestamp
  const projects = await loadProjects();
  const project = projects.find(p => p.id === projectId);
  if (project) {
    project.updatedAt = new Date().toISOString();
    await saveProjectsMetadata(projects);
  }
}

// Add a new file to project
export async function addFile(projectId: string, filename: string, language: FileRef['language']): Promise<FileRef> {
  const projects = await loadProjects();
  const project = projects.find(p => p.id === projectId);
  if (!project) {
    throw new Error('Project not found');
  }
  
  const fileId = generateId();
  const newFile: FileRef = {
    id: fileId,
    path: filename,
    language,
    title: filename,
  };
  
  project.files.push(newFile);
  project.updatedAt = new Date().toISOString();
  await saveProjectsMetadata(projects);
  
  // Create empty file
  const filePath = `${PROJECTS_DIR}${projectId}/${filename}`;
  await FileSystem.writeAsStringAsync(filePath, '');
  
  return newFile;
}

// Delete a file from project
export async function deleteFile(projectId: string, fileId: string): Promise<void> {
  const projects = await loadProjects();
  const project = projects.find(p => p.id === projectId);
  if (!project) {
    throw new Error('Project not found');
  }
  
  const fileIndex = project.files.findIndex(f => f.id === fileId);
  if (fileIndex === -1) {
    throw new Error('File not found');
  }
  
  const file = project.files[fileIndex];
  project.files.splice(fileIndex, 1);
  project.updatedAt = new Date().toISOString();
  await saveProjectsMetadata(projects);
  
  // Delete file
  const filePath = `${PROJECTS_DIR}${projectId}/${file.path}`;
  try {
    await FileSystem.deleteAsync(filePath, { idempotent: true });
  } catch (error) {
    console.error('Failed to delete file:', error);
  }
}

// Rename a file
export async function renameFile(projectId: string, fileId: string, newName: string): Promise<void> {
  const projects = await loadProjects();
  const project = projects.find(p => p.id === projectId);
  if (!project) {
    throw new Error('Project not found');
  }
  
  const file = project.files.find(f => f.id === fileId);
  if (!file) {
    throw new Error('File not found');
  }
  
  const oldPath = `${PROJECTS_DIR}${projectId}/${file.path}`;
  const newPath = `${PROJECTS_DIR}${projectId}/${newName}`;
  
  // Move file
  await FileSystem.moveAsync({ from: oldPath, to: newPath });
  
  // Update metadata
  file.path = newName;
  file.title = newName;
  project.updatedAt = new Date().toISOString();
  await saveProjectsMetadata(projects);
}