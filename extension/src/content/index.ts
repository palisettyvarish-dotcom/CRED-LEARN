/**
 * CRED LEARN AI - Content Script
 * Detects news/information articles and extracts title, author, date, body content, and user selections.
 * Operates strictly in the background without altering the page or interrupting browsing.
 */

import { ExtractedPageContent } from '../types';

function isLikelyNewsOrArticlePage(): boolean {
  // Check OpenGraph type
  const ogType = document.querySelector('meta[property="og:type"]')?.getAttribute('content');
  if (ogType === 'article') return true;

  // Check Schema.org JSON-LD
  const jsonLdScripts = document.querySelectorAll('script[type="application/ld+json"]');
  for (const script of Array.from(jsonLdScripts)) {
    try {
      const text = script.textContent || '';
      if (text.includes('NewsArticle') || text.includes('BlogPosting') || text.includes('Article') || text.includes('Report')) {
        return true;
      }
    } catch {
      // Ignore JSON parse errors
    }
  }

  // Check HTML semantic elements
  if (document.querySelector('article')) return true;

  // Check text density heuristic
  const paragraphs = document.querySelectorAll('p');
  let substantiveParagraphs = 0;
  for (const p of Array.from(paragraphs)) {
    if ((p.textContent || '').trim().length > 60) {
      substantiveParagraphs++;
    }
  }

  return substantiveParagraphs >= 3;
}

function extractMetadata(): {
  title: string;
  author: string | null;
  publishedDate: string | null;
  content: string;
} {
  // Extract Title
  let title = (
    document.querySelector('meta[property="og:title"]')?.getAttribute('content') ||
    document.querySelector('meta[name="twitter:title"]')?.getAttribute('content') ||
    document.querySelector('h1')?.textContent ||
    document.title ||
    ''
  ).trim();

  // Clean trailing site names from title (e.g. "Headline - The Daily News")
  title = title.replace(/\s+[|\-–—]\s+[^|\-–—]+$/, '').trim();

  // Extract Author
  let author = (
    document.querySelector('meta[name="author"]')?.getAttribute('content') ||
    document.querySelector('meta[property="article:author"]')?.getAttribute('content') ||
    document.querySelector('[rel="author"]')?.textContent ||
    document.querySelector('.author, .byline, [itemprop="author"]')?.textContent ||
    null
  );
  if (author) {
    author = author.replace(/^(by|written by)\s+/i, '').trim();
    if (author.length > 50) author = author.slice(0, 50);
  }

  // Extract Date
  const dateStr = (
    document.querySelector('meta[property="article:published_time"]')?.getAttribute('content') ||
    document.querySelector('meta[name="pubdate"]')?.getAttribute('content') ||
    document.querySelector('meta[name="date"]')?.getAttribute('content') ||
    document.querySelector('time[datetime]')?.getAttribute('datetime') ||
    document.querySelector('time')?.textContent ||
    null
  );

  // Extract Content (prefer article/MediaWiki parser output over generic main chrome)
  let container: Element | null =
    document.querySelector('#mw-content-text .mw-parser-output') ||
    document.querySelector('article') ||
    document.querySelector('[role="main"]') ||
    document.querySelector('main') ||
    document.querySelector('.article-body, .article-content, .story-body, .post-content');

  let textNodes: string[] = [];

  if (container) {
    const clone = container.cloneNode(true) as HTMLElement;
    // Strip non-content tags, Wikipedia infoboxes/TOCs/hatnotes/citations, and ads
    const toRemove = clone.querySelectorAll(
      'script, style, nav, aside, footer, header, noscript, svg, form, ' +
      '.ad, .ads, .social-share, .infobox, .navbox, .vertical-navbox, .sidebar, ' +
      '#toc, .toc, .vector-toc, .hatnote, .mw-editsection, .reflist, .references, ' +
      '.shortdescription, sup.reference, .ambox, .mbox-small, table'
    );
    toRemove.forEach((el) => el.remove());

    const ps = clone.querySelectorAll('p, blockquote');
    ps.forEach((node) => {
      const text = (node.textContent || '')
        .replace(/\[\d+\]|\[citation needed\]|\[note \d+\]/gi, '')
        .replace(/\s+/g, ' ')
        .trim();
      if (text.length > 35) {
        textNodes.push(text);
      }
    });
  }

  if (textNodes.length === 0) {
    // Fallback 1: collect all substantial paragraphs across the document
    const ps = document.querySelectorAll('p');
    ps.forEach((p) => {
      const text = (p.textContent || '').trim();
      if (text.length > 40 && !p.closest('nav, footer, header, aside')) {
        textNodes.push(text);
      }
    });
  }

  // Fallback 2: If still empty or very short, extract text from document body
  if (textNodes.join('\n\n').trim().length < 80) {
    try {
      const bodyClone = document.body.cloneNode(true) as HTMLElement;
      const nonContent = bodyClone.querySelectorAll('script, style, nav, aside, footer, header, noscript, svg, form, iframe, button');
      nonContent.forEach((el) => el.remove());
      const rawText = (bodyClone.innerText || bodyClone.textContent || '')
        .split('\n')
        .map((l) => l.trim())
        .filter((l) => l.length > 30)
        .join('\n\n');
      if (rawText.length > 50) {
        textNodes = [rawText];
      }
    } catch {
      // Fallback safe
    }
  }

  const content = textNodes.join('\n\n').slice(0, 15000);

  return {
    title,
    author,
    publishedDate: dateStr,
    content,
  };
}

export function extractPageData(): ExtractedPageContent {
  const meta = extractMetadata();
  const selected = window.getSelection()?.toString().trim() || null;
  const isArticle = isLikelyNewsOrArticlePage();

  return {
    url: window.location.href,
    title: meta.title,
    author: meta.author,
    published_date: meta.publishedDate,
    content: meta.content,
    selectedText: selected,
    isLikelyArticle: isArticle,
  };
}

// Message Listener for requests from background worker and sidepanel
chrome.runtime.onMessage.addListener((request, _sender, sendResponse) => {
  if (request.type === 'EXTRACT_PAGE_CONTENT') {
    const data = extractPageData();
    sendResponse({ success: true, data });
  } else if (request.type === 'GET_SELECTION') {
    const selected = window.getSelection()?.toString().trim() || null;
    sendResponse({ success: true, selectedText: selected });
  } else if (request.type === 'PING') {
    sendResponse({ success: true, message: 'CRED LEARN AI Content Script Active' });
  }
  return true;
});
