// Copies the repo's weekly challenge files (../../challenges/WEEK.json) into the RUNNING local
// Firestore emulator so the app's "This week" tab reads them from Firestore. Emulator only.
import { readFileSync, readdirSync } from 'node:fs';
import { initializeTestEnvironment } from '@firebase/rules-unit-testing';
import { doc, setDoc } from 'firebase/firestore';

const dir = new URL('../../../challenges/', import.meta.url);
const env = await initializeTestEnvironment({ projectId: 'demo-21fun', firestore: { host: '127.0.0.1', port: 8085} });
await env.withSecurityRulesDisabled(async (ctx) => {
  for (const f of readdirSync(dir).filter((n) => n.endsWith('.json'))) {
    const ch = JSON.parse(readFileSync(new URL(f, dir), 'utf8'));
    await setDoc(doc(ctx.firestore(), 'challenges', ch.week_id), ch);
    console.log('seeded challenge', ch.week_id);
  }
});
await env.cleanup();
