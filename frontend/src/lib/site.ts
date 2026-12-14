export const SITE_NAME = "Testonia";

export interface NavItem {
  label: string;
  href: string;
}

export const NAV_ITEMS: NavItem[] = [
  { label: "Repertuar", href: "/repertuar" },
  { label: "Moja rezerwacja", href: "/rezerwacja" },
];

/** Czy pozycja menu ma być podświetlona dla bieżącej ścieżki (także podstron, np. /repertuar/3). */
export function isActive(href: string, pathname: string): boolean {
  const path = pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;
  return path === href || path.startsWith(`${href}/`);
}
