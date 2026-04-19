import type { Metadata, Viewport } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { Providers } from "@/components/providers";

// ============================================
// Font Configuration
// ============================================

const inter = Inter({
  subsets: ["latin", "latin-ext"],
  variable: "--font-inter",
  display: "swap",
  preload: true,
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin", "latin-ext"],
  variable: "--font-mono",
  display: "swap",
  preload: true,
});

// ============================================
// Metadata Configuration
// ============================================

export const metadata: Metadata = {
  title: {
    default: "SynthAI Pro - Synthetic Data Generation Platform",
    template: "%s | SynthAI Pro",
  },
  description:
    "Generate high-quality synthetic AI training data with multi-LLM consensus, HITL review, and automated quality scoring. SynthAI Pro powers the next generation of AI development.",
  keywords: [
    "synthetic data",
    "AI training data",
    "LLM",
    "data generation",
    "HITL",
    "human-in-the-loop",
    "RAG",
    "SynthAI",
    "Thailand",
    "ข้อมูลสังเคราะห์",
  ],
  authors: [{ name: "SynthAI Pro Team" }],
  creator: "SynthAI Pro",
  publisher: "SynthAI Pro",
  metadataBase: new URL("https://synthai.pro"),
  alternates: {
    canonical: "/",
    languages: {
      "en-US": "/en",
      "th-TH": "/th",
    },
  },
  openGraph: {
    type: "website",
    locale: "en_US",
    alternateLocale: "th_TH",
    url: "https://synthai.pro",
    siteName: "SynthAI Pro",
    title: "SynthAI Pro - AI-Powered Music Generation Platform",
    description:
      "Transform your ideas into professional music with AI. Create, edit, and produce high-quality tracks in minutes.",
    images: [
      {
        url: "/og-image.jpg",
        width: 1200,
        height: 630,
        alt: "SynthAI Pro - AI Music Generation Platform",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    site: "@synthai_pro",
    creator: "@synthai_pro",
    title: "SynthAI Pro - AI-Powered Music Generation",
    description:
      "Transform your ideas into professional music with AI. Create, edit, and produce high-quality tracks in minutes.",
    images: ["/twitter-image.jpg"],
  },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      "max-video-preview": -1,
      "max-image-preview": "large",
      "max-snippet": -1,
    },
  },
  verification: {
    google: "your-google-verification-code",
  },
  category: "technology",
};

// ============================================
// Viewport Configuration
// ============================================

export const viewport: Viewport = {
  themeColor: "hsl(0 0% 100%)",
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
  userScalable: true,
  colorScheme: "light",
};

// ============================================
// Root Layout Component
// ============================================

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      dir="ltr"
      className={`${inter.variable} ${jetbrainsMono.variable}`}
      suppressHydrationWarning
    >
      <head>
        {/* Preconnect to external domains */}
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          rel="preconnect"
          href="https://fonts.gstatic.com"
          crossOrigin="anonymous"
        />

        {/* Favicon */}
        <link rel="icon" href="/favicon.ico" sizes="any" />
        <link rel="icon" href="/icon.svg" type="image/svg+xml" />
        <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
        <link rel="manifest" href="/manifest.json" />

        {/* Theme color for mobile browsers */}
        <meta name="theme-color" content="hsl(0 0% 100%)" />

        {/* Apple specific */}
        <meta name="apple-mobile-web-app-capable" content="yes" />
        <meta
          name="apple-mobile-web-app-status-bar-style"
          content="default"
        />
        <meta name="apple-mobile-web-app-title" content="SynthAI Pro" />

        {/* Microsoft specific */}
        <meta name="msapplication-TileColor" content="hsl(221 83% 53%)" />
        <meta name="msapplication-config" content="/browserconfig.xml" />
      </head>
      <body
        className={`
          ${inter.className}
          min-h-screen
          bg-background
          text-foreground
          antialiased
          selection:bg-primary/30
          selection:text-foreground
        `}
      >
        {/* Background gradient overlay */}
        <div
          className="fixed inset-0 pointer-events-none z-0"
          aria-hidden="true"
        >
          <div className="absolute inset-0 bg-gradient-radial from-background via-background to-background" />
          <div className="absolute top-0 left-1/4 w-96 h-96 bg-primary/5 rounded-full blur-3xl" />
          <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-accent/5 rounded-full blur-3xl" />
        </div>

        {/* Noise texture overlay */}
        <div
          className="fixed inset-0 pointer-events-none z-0 opacity-[0.015]"
          style={{
            backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noiseFilter'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noiseFilter)'/%3E%3C/svg%3E")`,
          }}
          aria-hidden="true"
        />

        {/* Main content */}
        <Providers>
          <div className="relative z-10 flex flex-col min-h-screen">
            {children}
          </div>
        </Providers>

        {/* Toast notifications container */}
        <div id="toast-container" className="fixed bottom-4 right-4 z-50" />
      </body>
    </html>
  );
}
