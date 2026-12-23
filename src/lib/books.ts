import { getCollection, type CollectionEntry } from 'astro:content';

export type BookPage = CollectionEntry<'books'>;
export interface BookSection {
  number: string;
  title: string;
}
export interface BookChapter extends BookSection {
  sections: BookSection[];
}
export interface Book {
  slug: string;
  title: string;
  subtitle: string;
  parts: { title: string; chapters: BookChapter[] }[];
  /** Pages that exist, in reading order. */
  pages: BookPage[];
}

const contents = import.meta.glob<Omit<Book, 'slug' | 'pages'>>('../content/books/*/book.json', {
  eager: true,
  import: 'default',
});

export async function getBooks(): Promise<Book[]> {
  const all = await getCollection('books');
  return Object.entries(contents).map(([file, book]) => {
    const slug = file.split('/').at(-2)!;
    const order = book.parts.flatMap((p) => p.chapters.flatMap((c) => [c.number, ...c.sections.map((s) => s.number)]));
    const pages = all
      .filter((p) => p.id.startsWith(`${slug}/`))
      .sort((a, b) => order.indexOf(a.data.number) - order.indexOf(b.data.number));
    return { slug, ...book, pages };
  });
}

export function bookUrl(slug: string, number?: string): string {
  return number ? `/books/${slug}/${number.replace('.', '-')}/` : `/books/${slug}/`;
}

/** "1장" for a chapter, "부록 A" for an appendix, "1.3" for a section. */
export function numberLabel(number: string): string {
  if (number.includes('.')) return number;
  return /^\d/.test(number) ? `${number}장` : `부록 ${number}`;
}

export async function bookUrls(): Promise<string[]> {
  return (await getBooks()).flatMap((b) => [bookUrl(b.slug), ...b.pages.map((p) => bookUrl(b.slug, p.data.number))]);
}
