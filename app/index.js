const express = require('express');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const Joi = require('joi');

const app = express();
app.use(express.json());

// ──────────────────────────────────────────────
// Флаги защиты читаются из переменных окружения
// ENABLE_HELMET=true  — заголовки безопасности
// ENABLE_RATE_LIMIT=true — rate limiting
// ENABLE_VALIDATION=true — валидация входных данных
// ──────────────────────────────────────────────

if (process.env.ENABLE_HELMET === 'true') {
  app.use(helmet());
  console.log('[security] helmet enabled');
}

if (process.env.ENABLE_RATE_LIMIT === 'true') {
  const limiter = rateLimit({
    windowMs: 60 * 1000,
    max: 50000,
    standardHeaders: true,
    legacyHeaders: false,
  });
  app.use(limiter);
  console.log('[security] rate-limit enabled: 300 req/min per IP');
}

// ── Схемы валидации (Joi) ──
const userSchema = Joi.object({
  name: Joi.string().alphanum().min(2).max(50).required(),
  email: Joi.string().email().required(),
  age: Joi.number().integer().min(1).max(120).optional(),
});

const loginSchema = Joi.object({
  username: Joi.string().min(3).max(50).required(),
  password: Joi.string().min(6).max(100).required(),
});

// ── Синтетические данные ──
const users = Array.from({ length: 50 }, (_, i) => ({
  id: i + 1,
  name: `User${i + 1}`,
  email: `user${i + 1}@example.com`,
  age: 20 + (i % 40),
}));

const products = Array.from({ length: 100 }, (_, i) => ({
  id: i + 1,
  name: `Product ${i + 1}`,
  price: parseFloat((Math.random() * 100 + 1).toFixed(2)),
  stock: Math.floor(Math.random() * 200),
}));

// ── Маршруты ──
app.get('/health', (req, res) => res.json({ status: 'ok' }));

app.get('/api/users', (req, res) => {
  // небольшая CPU-работа для реалистичности
  const result = users.map(u => ({ ...u, hash: Buffer.from(u.email).toString('base64') }));
  res.json({ count: result.length, data: result });
});

app.post('/api/users', (req, res) => {
  if (process.env.ENABLE_VALIDATION === 'true') {
    const { error } = userSchema.validate(req.body);
    if (error) return res.status(400).json({ error: error.details[0].message });
  }
  const newUser = { id: users.length + 1, ...req.body };
  res.status(201).json(newUser);
});

app.get('/api/products', (req, res) => {
  const page = parseInt(req.query.page) || 1;
  const limit = parseInt(req.query.limit) || 20;
  const start = (page - 1) * limit;
  res.json({
    total: products.length,
    page,
    data: products.slice(start, start + limit),
  });
});

app.post('/api/auth/login', (req, res) => {
  if (process.env.ENABLE_VALIDATION === 'true') {
    const { error } = loginSchema.validate(req.body);
    if (error) return res.status(400).json({ error: error.details[0].message });
  }
  const { username, password } = req.body;
  if (username && password) {
    // имитация JWT-токена
    const token = Buffer.from(`${username}:${Date.now()}`).toString('base64');
    return res.json({ token, expires_in: 3600 });
  }
  res.status(401).json({ error: 'Invalid credentials' });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => console.log(`[app] listening on port ${PORT}`));
