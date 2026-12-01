/**
 * TruthGuard AI - Background Service Worker (Manifest V3)
 * Manages side panel opening, context menus, and storage state.
 */

// Enable side panel to open upon clicking the extension action toolbar button
chrome.sidePanel
  ?.setPanelBehavior({ openPanelOnActionClick: true })
  .catch((err) => console.log('Side panel behavior set notice:', err));

// Set up Context Menu on install
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: 'truthguard-analyze-selection',
    title: 'Analyze selection with CRED LEARN AI',
    contexts: ['selection'],
  });

  chrome.contextMenus.create({
    id: 'truthguard-open-panel',
    title: 'Open CRED LEARN AI',
    contexts: ['page'],
  });
});

// Handle Context Menu clicks
chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  if (!tab || !tab.id) return;

  if (info.menuItemId === 'truthguard-analyze-selection' && info.selectionText) {
    // Save selected text to storage so side panel picks it up immediately
    await chrome.storage.local.set({
      pendingSelection: {
        text: info.selectionText,
        pageUrl: tab.url || '',
        pageTitle: tab.title || '',
        timestamp: Date.now(),
      },
    });

    // Open side panel
    try {
      await chrome.sidePanel.open({ tabId: tab.id });
    } catch (e) {
      console.warn('Could not open side panel directly:', e);
    }
  } else if (info.menuItemId === 'truthguard-open-panel') {
    try {
      await chrome.sidePanel.open({ tabId: tab.id });
    } catch (e) {
      console.warn('Could not open side panel:', e);
    }
  }
});
