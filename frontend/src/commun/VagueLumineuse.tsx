type Props = {
  className?: string;
};

export default function VagueLumineuse({ className = "" }: Props) {
  return (
    <svg
      className={`vague-lumineuse ${className}`.trim()}
      viewBox="0 0 900 140"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="vague-trait" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#ffffff" stopOpacity="0" />
          <stop offset="0.22" stopColor="#ffffff" stopOpacity="1" />
          <stop offset="0.62" stopColor="#7ee0cc" stopOpacity="1" />
          <stop offset="1" stopColor="#6fcdb6" stopOpacity="0" />
        </linearGradient>
        <filter id="vague-halo" x="-10%" y="-80%" width="120%" height="260%">
          <feGaussianBlur stdDeviation="6.5" />
        </filter>
      </defs>
      <path
        d="M0 86 C 180 18, 340 128, 520 62 S 760 18, 900 74"
        fill="none"
        stroke="url(#vague-trait)"
        strokeWidth="9"
        opacity="0.85"
        filter="url(#vague-halo)"
      />
      <path
        d="M0 86 C 180 18, 340 128, 520 62 S 760 18, 900 74"
        fill="none"
        stroke="url(#vague-trait)"
        strokeWidth="2.1"
      />
    </svg>
  );
}
