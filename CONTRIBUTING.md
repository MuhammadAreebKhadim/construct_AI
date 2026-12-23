# Contributing to ConstructAI

Thank you for your interest in contributing to ConstructAI! We welcome contributions from the community.

## 🤝 How to Contribute

### Reporting Bugs

1. Check if the bug has already been reported in [Issues](https://github.com/MuhammadAreebKhadim/construct_AI/issues)
2. If not, create a new issue with:
   - Clear title and description
   - Steps to reproduce
   - Expected vs actual behavior
   - Screenshots if applicable
   - Environment details (OS, Python version, Node version)

### Suggesting Features

1. Check if the feature has been suggested in [Issues](https://github.com/MuhammadAreebKhadim/construct_AI/issues)
2. Create a new issue with:
   - Clear description of the feature
   - Use cases and benefits
   - Possible implementation approach

### Pull Requests

1. **Fork the repository**
2. **Clone your fork**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/construct_AI.git
   ```
3. **Create a feature branch**:
   ```bash
   git checkout -b feature/YourFeatureName
   ```
4. **Make your changes**
5. **Test your changes**:
   ```bash
   # Backend tests
   cd backend
   pytest

   # Frontend tests
   cd frontend
   npm test
   ```
6. **Commit your changes**:
   ```bash
   git commit -m "Add: Brief description of your changes"
   ```
7. **Push to your fork**:
   ```bash
   git push origin feature/YourFeatureName
   ```
8. **Open a Pull Request** from your fork to our main branch

## 📝 Coding Standards

### Python (Backend)
- Follow [PEP 8](https://pep8.org/) style guide
- Use type hints
- Write docstrings for functions and classes
- Keep functions focused and small
- Use meaningful variable names

### TypeScript/React (Frontend)
- Follow [Airbnb JavaScript Style Guide](https://github.com/airbnb/javascript)
- Use TypeScript strict mode
- Write JSDoc comments for complex functions
- Use functional components with hooks
- Keep components small and reusable

### Commit Messages
Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

**Examples:**
```
feat(detection): Add real-time video processing
fix(auth): Resolve JWT token expiration issue
docs(readme): Update installation instructions
```

## 🧪 Testing

### Backend Testing
```bash
cd backend
pytest -v
pytest --cov=app tests/
```

### Frontend Testing
```bash
cd frontend
npm test
npm run test:coverage
```

### Manual Testing Checklist
- [ ] Backend server starts without errors
- [ ] Frontend builds successfully
- [ ] Login works with test credentials
- [ ] API endpoints return expected responses
- [ ] UI components render correctly
- [ ] File uploads work
- [ ] PPE detection produces results

## 📚 Documentation

- Update README.md for significant changes
- Add docstrings to new functions/classes
- Update API documentation if endpoints change
- Add comments for complex logic
- Create wiki pages for new features

## 🔍 Code Review Process

1. All PRs require at least one approval
2. CI/CD checks must pass
3. Code should follow project standards
4. Tests should cover new functionality
5. Documentation should be updated

## 🚀 Development Setup

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 13+
- Git

### Setup Steps
1. Clone the repository
2. Set up backend (see README.md)
3. Set up frontend (see README.md)
4. Create a feature branch
5. Make your changes
6. Test thoroughly
7. Submit a PR

## ❓ Questions?

Feel free to:
- Open an issue for questions
- Join our discussions
- Contact the maintainers

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

**Happy Contributing! 🎉**
