import { latest } from '../../lib/data.js';
export const GET = () => new Response(JSON.stringify(latest), { headers: { 'Content-Type': 'application/json' } });
