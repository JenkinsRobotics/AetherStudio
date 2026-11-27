import { api } from './api';
import { encodeFile } from './drive-api';

/** Only registered, product-owned entry points can supply native file bytes. */
const factories: Record<string, string> = {
  map: '/map/create-document.js',
  animation: '/animation/create-document.js', sketch: '/sketch/create-document.js', io: '/io/create-document.js',
};
export async function createNativeFile<T>(app: string, kind: string, name: string, destination: object, service: 'library' | 'drive' = 'library'): Promise<T> {
  if (app === 'cad') {
    // One CAD document type; a Part starts with Part 1, an Assembly with an empty Main Assembly.
    const base = name.trim().replace(/\.aethercad$/i, '').trim();
    return api<T>('/api/library/project_create', { app, name: base, packaging: kind === 'assembly' ? 'assembly' : 'project', ...destination });
  }
  const moduleURL = factories[app];
  if (!moduleURL) throw new Error('This app does not support file creation yet.');
  const product: { createDocument: (name: string) => File | Promise<File> } = await import(/* @vite-ignore */ moduleURL);
  const file = await product.createDocument(name);
  return api<T>(`/api/${service}/create`, { app, name: file.name, kind: 'file', data_base64: await encodeFile(file), ...destination });
}
