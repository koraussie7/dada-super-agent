-- Complete SQLite schema for SvelteKit community platform
-- Run via: sqlite3 data/kbizhub.db < this_file

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- Users
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT,
    email TEXT,
    nickname TEXT NOT NULL,
    avatar TEXT DEFAULT NULL,
    provider TEXT DEFAULT 'local',
    provider_id TEXT,
    role TEXT DEFAULT 'user',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Boards (게시판 + 소모임)
CREATE TABLE IF NOT EXISTS boards (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    icon TEXT DEFAULT 'message-square',
    type TEXT DEFAULT 'board',  -- 'board', 'gallery', 'group'
    parent_id TEXT DEFAULT NULL,
    sort_order INTEGER DEFAULT 0,
    is_active INTEGER DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Posts
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    board_id TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    author_nick TEXT NOT NULL,
    is_notice INTEGER DEFAULT 0,
    view_count INTEGER DEFAULT 0,
    comment_count INTEGER DEFAULT 0,
    recommend_count INTEGER DEFAULT 0,
    has_image INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (board_id) REFERENCES boards(id),
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Comments
CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    author_nick TEXT NOT NULL,
    recommend_count INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Gallery
CREATE TABLE IF NOT EXISTS gallery (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    image_url TEXT NOT NULL,
    description TEXT DEFAULT '',
    user_id INTEGER NOT NULL,
    author_nick TEXT NOT NULL,
    view_count INTEGER DEFAULT 0,
    recommend_count INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Post recommendation tracking (unique per user per post)
CREATE TABLE IF NOT EXISTS post_recommends (
    post_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (post_id, user_id),
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Auth sessions
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    expires_at DATETIME NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_posts_board_id ON posts(board_id);
CREATE INDEX IF NOT EXISTS idx_posts_created_at ON posts(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_posts_recommend ON posts(recommend_count DESC);
CREATE INDEX IF NOT EXISTS idx_comments_post_id ON comments(post_id);
CREATE INDEX IF NOT EXISTS idx_gallery_created ON gallery(created_at DESC);

-- =============================================
-- Seed data: Korean community boards (default)
-- =============================================
-- Main boards
INSERT OR IGNORE INTO boards (id, name, icon, type, sort_order) VALUES
('notice', '공지사항', 'megaphone', 'board', 1),
('free', '자유게시판', 'message-square', 'board', 2),
('qna', '질문과 답변', 'help-circle', 'board', 3),
('news', '새소식', 'newspaper', 'board', 4),
('economy', '경제/비즈니스', 'trending-up', 'board', 5),
('deal', '알뜰구매', 'shopping-bag', 'board', 6),
('gallery-board', '갤러리', 'image', 'gallery', 7),
('selfpromo', '직접홍보', 'external-link', 'board', 8),
('archive', '자료실', 'archive', 'board', 9),
('referral', '레퍼럴', 'link', 'board', 10);

-- Groups (소모임 / sub-communities)
INSERT OR IGNORE INTO boards (id, name, icon, type, sort_order) VALUES
('car', '굴러간당', 'car', 'group', 20),
('ai', 'AI당', 'cpu', 'group', 21),
('stock', '주식한당', 'bar-chart', 'group', 22),
('development', '개발한당', 'code', 'group', 23),
('photo', '찰칵찍당', 'camera', 'group', 24),
('overseas', '바다건너당', 'globe', 'group', 25),
('bicycle', '자전거당', 'bike', 'group', 26),
('running', '달린당', 'footprints', 'group', 27),
('gym', '땀흘린당', 'dumbbell', 'group', 28),
('cat', '냐옹이당', 'cat', 'group', 29),
('macmoang', '맥모앙', 'monitor', 'group', 30),
('linux', '리눅서당', 'terminal', 'group', 31),
('writing', '글쓴당', 'pen-tool', 'group', 32),
('seniorcenter', '경로당', 'heart', 'group', 33),
('hike', '등산한당', 'mountain', 'group', 34);

-- Hot posts ranking query
-- Uses weighted score: recommend + comment*2 + view*0.1
SELECT p.*, b.name as board_name
FROM posts p
JOIN boards b ON p.board_id = b.id
WHERE p.created_at >= datetime('now', '-24 hours')
ORDER BY (p.recommend_count + p.comment_count * 2 + p.view_count * 0.1) DESC
LIMIT 15;

-- Promote user to admin
-- UPDATE users SET role = 'admin' WHERE username = 'your_admin';
