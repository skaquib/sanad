import ar from "./ar.json";
import en from "./en.json";

type Tree = { [key: string]: string | Tree };

function keys(tree: Tree, prefix = ""): string[] {
  return Object.entries(tree).flatMap(([k, v]) =>
    typeof v === "string" ? [`${prefix}${k}`] : keys(v, `${prefix}${k}.`),
  );
}

function placeholders(message: string): string[] {
  return [...message.matchAll(/\{(\w+)[,}]/g)].map((m) => m[1]!).sort();
}

function get(tree: Tree, path: string): string {
  return path.split(".").reduce<Tree | string>((node, k) => (node as Tree)[k]!, tree) as string;
}

// CI guard: a missing Arabic string would show a raw key like "dashboard.title" to users.
describe("translation catalogs", () => {
  it("Arabic and English have exactly the same keys", () => {
    expect(keys(ar as Tree).sort()).toEqual(keys(en as Tree).sort());
  });

  it("every translation keeps the same {placeholders}", () => {
    for (const key of keys(en as Tree)) {
      expect(placeholders(get(ar as Tree, key)), key).toEqual(placeholders(get(en as Tree, key)));
    }
  });
});
