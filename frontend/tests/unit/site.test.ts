import { describe, expect, it } from "vitest";
import { NAV_ITEMS, isActive } from "../../src/lib/site";

describe("isActive", () => {
  it("podświetla dokładnie pasującą ścieżkę", () => {
    expect(isActive("/repertuar", "/repertuar")).toBe(true);
  });

  it("podświetla podstrony sekcji", () => {
    expect(isActive("/repertuar", "/repertuar/3")).toBe(true);
  });

  it("ignoruje ukośnik na końcu", () => {
    expect(isActive("/repertuar", "/repertuar/")).toBe(true);
  });

  it("nie myli sekcji o podobnym początku nazwy", () => {
    expect(isActive("/rezerwacja", "/repertuar")).toBe(false);
  });

  it("nie podświetla niczego na stronie głównej", () => {
    expect(NAV_ITEMS.some((item) => isActive(item.href, "/"))).toBe(false);
  });
});
