# Stage 2 frontend review

The React and TypeScript frontend uses Vite and locally compiled Tailwind CSS. Open `/#student` for the learning desk and the 15-stage roadmap, or `/#admin` for local operations. Direct links, reloads, Back and Forward use browser history. The existing foundation and roadmap anchors remain available. An unknown location offers a return link.

Both layouts share a section panel, service status panel, theme selector and application error boundary. Semantic color tokens define text, surfaces, borders, buttons and focus outlines. The system theme follows the device preference; explicit light and dark selections persist in local browser storage. The layout shifts to one column on small screens. Keyboard users can skip directly to the current workspace.

The service panel requests the existing versioned API endpoints with a deadline. It displays individual unavailable states and provides a retry. A rendering failure offers a reload. The admin preview has no privileged operations. Registration, permissions, student progress and content management belong to their later roadmap stages.

## Local verification

The TypeScript and Vite production build passed. Six unit tests passed, including error-boundary recovery. Eight Chromium tests passed against the production assets and the existing local Flask, MySQL and Redis stack. They cover desktop/mobile rendering, workspace navigation, history, theme persistence, keyboard focus, unknown links and service retry after a simulated network failure. Four of the eight run axe on the student/admin layouts in light/dark themes at 360px width. The configured WCAG A/AA rules reported zero violations. Manual screen-reader testing and cross-browser certification remain unverified.

The unchanged backend and catalog retain their Stage 1 evidence. Stage 2 uses the real local backend on port 5000 and serves the frontend preview on port 5174. The GitHub workflow definitions remain local. See [browser output](evidence/README.md).
