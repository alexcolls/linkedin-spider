// The repo's own installer, so the site never serves a stale copy
import script from '../../../install.ps1?raw';

export const GET = () => new Response(script);
