import svg from '../assets/spider.svg?raw';

export const GET = () => new Response(svg, { headers: { 'Content-Type': 'image/svg+xml' } });
