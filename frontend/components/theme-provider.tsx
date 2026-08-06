"use client";

import type { ComponentProps } from "react";
import { ThemeProvider as NextThemesProvider } from "next-themes";

// ComponentProps<typeof NextThemesProvider> (rather than importing a type
// from next-themes/dist/*) avoids depending on a subpath the package's
// "exports" map may not expose across versions.
export function ThemeProvider({ children, ...props }: ComponentProps<typeof NextThemesProvider>) {
  return <NextThemesProvider {...props}>{children}</NextThemesProvider>;
}
