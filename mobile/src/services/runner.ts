import { RunResult } from '../types';

// JavaScript runner using eval (for MVP)
export async function runJavaScript(code: string): Promise<RunResult> {
  const startTime = Date.now();
  const logs: string[] = [];
  let error: string | undefined;
  
  // Override console methods to capture output
  const consoleLog = console.log;
  const consoleError = console.error;
  const consoleWarn = console.warn;
  
  console.log = (...args: any[]) => {
    logs.push(args.map(arg => 
      typeof arg === 'object' ? JSON.stringify(arg, null, 2) : String(arg)
    ).join(' '));
  };
  
  console.error = (...args: any[]) => {
    logs.push(`[ERROR] ${args.map(arg => 
      typeof arg === 'object' ? JSON.stringify(arg, null, 2) : String(arg)
    ).join(' ')}`);
  };
  
  console.warn = (...args: any[]) => {
    logs.push(`[WARN] ${args.map(arg => 
      typeof arg === 'object' ? JSON.stringify(arg, null, 2) : String(arg)
    ).join(' ')}`);
  };
  
  try {
    // Wrap code in async function to support await
    const wrappedCode = `(async () => {
      try {
        ${code}
      } catch (err) {
        throw err;
      }
    })()`;
    
    // Execute with timeout
    const promise = eval(wrappedCode);
    const timeoutPromise = new Promise((_, reject) => {
      setTimeout(() => reject(new Error('Execution timeout (5s)')), 5000);
    });
    
    await Promise.race([promise, timeoutPromise]);
    
  } catch (err) {
    error = err instanceof Error ? err.message : String(err);
    if (error.includes('Execution timeout')) {
      logs.push(`\n⚠️ ${error}`);
    }
  } finally {
    // Restore console methods
    console.log = consoleLog;
    console.error = consoleError;
    console.warn = consoleWarn;
  }
  
  const executionTime = Date.now() - startTime;
  
  return {
    success: !error,
    output: logs.join('\n') || '(No output)',
    error,
    executionTime,
  };
}

// Stub runners for other languages (to be implemented later)
export async function runPython(code: string): Promise<RunResult> {
  return {
    success: false,
    output: '',
    error: 'Python execution is not yet supported in this version.\n\nJavaScript is currently supported for on-device execution.',
    executionTime: 0,
  };
}

export async function runTypeScript(code: string): Promise<RunResult> {
  return {
    success: false,
    output: '',
    error: 'TypeScript execution is not yet supported in this version.\n\nUse JavaScript for on-device execution.',
    executionTime: 0,
  };
}

// Main runner function
export async function runCode(language: string, code: string): Promise<RunResult> {
  switch (language.toLowerCase()) {
    case 'javascript':
    case 'js':
      return runJavaScript(code);
    case 'python':
    case 'py':
      return runPython(code);
    case 'typescript':
    case 'ts':
      return runTypeScript(code);
    default:
      return {
        success: false,
        output: '',
        error: `Language '${language}' is not supported yet.\n\nSupported languages:\n- JavaScript`,
        executionTime: 0,
      };
  }
}