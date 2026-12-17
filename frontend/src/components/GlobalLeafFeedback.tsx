import React, { useEffect, useState } from 'react';

interface LeafBurst {
  id: number;
  x: number;
  y: number;
  dx: number;
  dy: number;
  rot: number;
  color: string;
}

const LEAF_COLORS = ['#2D5A34', '#4B7F47', '#6E9B54', '#8B5228'];

export const GlobalLeafFeedback: React.FC = () => {
  const [bursts, setBursts] = useState<LeafBurst[]>([]);

  useEffect(() => {
    let counter = 1;
    const handleClick = (e: MouseEvent) => {
      const target = e.target as HTMLElement | null;
      const btn = target?.closest('button, a[role="button"], .leaf-trigger');
      if (!btn) return;

      const rect = btn.getBoundingClientRect();
      const originX = e.clientX || rect.left + rect.width / 2;
      const originY = e.clientY || rect.top + rect.height / 2;

      const spawned: LeafBurst[] = [0, 1, 2, 3].map((i) => ({
        id: counter++,
        x: originX + (i - 1.5) * 8,
        y: originY - 4,
        dx: (i % 2 === 0 ? -1 : 1) * (18 + i * 11),
        dy: -(24 + i * 10),
        rot: (i % 2 === 0 ? -1 : 1) * (80 + i * 40),
        color: LEAF_COLORS[i % LEAF_COLORS.length],
      }));

      setBursts((prev) => [...prev.slice(-16), ...spawned]);
      window.setTimeout(() => {
        const ids = new Set(spawned.map((s) => s.id));
        setBursts((prev) => prev.filter((item) => !ids.has(item.id)));
      }, 820);
    };

    document.addEventListener('click', handleClick, true);
    return () => document.removeEventListener('click', handleClick, true);
  }, []);

  return (
    <>
      {bursts.map((b) => (
        <span
          key={b.id}
          aria-hidden="true"
          className="leaf-particle"
          style={
            {
              left: `${b.x}px`,
              top: `${b.y}px`,
              '--leaf-dx': `${b.dx}px`,
              '--leaf-dy': `${b.dy}px`,
              '--leaf-rot': `${b.rot}deg`,
            } as React.CSSProperties
          }
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
            <path
              d="M19 4C11 4 6 9 5 18C12 18 18 13 19 4Z"
              fill={b.color}
            />
            <path
              d="M5 19C8 14 12 10 17 7"
              stroke="#FAF8F2"
              strokeWidth="1.5"
              strokeLinecap="round"
            />
          </svg>
        </span>
      ))}
    </>
  );
};
