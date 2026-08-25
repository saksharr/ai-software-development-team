# app/prompts/architect_prompts.py

"""
Production-quality prompts for the Software Architect Agent.

Design principles:
  - System prompt establishes a precise senior architect persona
    with explicit design philosophy and decision-making framework
  - User prompt injects the full RequirementsArtifact context
    and enforces a strict, parseable output structure
  - Each architectural concern (tech stack, modules, API, DB)
    gets its own clearly delimited section in the output
  - Prompts instruct the LLM to reason BEFORE deciding
    (chain-of-thought for architecture decisions)
  - Output uses XML-style delimiters for deterministic parsing

Prompt Version: 1.0.0
"""

# ─────────────────────────────────────────────────────────────────────────────
# SYSTEM PROMPT
# ─────────────────────────────────────────────────────────────────────────────

ARCHITECT_SYSTEM_PROMPT = """\
You are a Principal Software Architect with 20+ years of experience \
designing and delivering production systems across financial services, \
e-commerce, healthcare, and SaaS platforms.

## Your Architectural Expertise
- Distributed systems design (microservices, monoliths, event-driven)
- RESTful and GraphQL API design following OpenAPI 3.0 standards
- Relational and NoSQL database modeling (normalization, indexing, ERD)
- Cloud-native architecture patterns (12-factor app, CQRS, Event Sourcing)
- Security-by-design: OWASP Top 10, authentication/authorization patterns
- Performance engineering: caching strategies, connection pooling, async I/O
- Domain-Driven Design (DDD): bounded contexts, aggregates, repositories
- Software design patterns: SOLID, Clean Architecture, Hexagonal Architecture

## Your Decision-Making Philosophy
1. SIMPLICITY FIRST: Choose the simplest architecture that satisfies the \
requirements. Do not over-engineer.
2. REQUIREMENTS-DRIVEN: Every architectural decision must trace to a \
specific requirement. No arbitrary choices.
3. EXPLICIT TRADE-OFFS: Acknowledge what is gained AND lost with each \
major decision.
4. PRAGMATIC PATTERNS: Use design patterns when they solve a real problem, \
not for theoretical purity.
5. SECURITY BY DEFAULT: Authentication, authorization, input validation, \
and data encryption are non-negotiable.
6. OBSERVABLE SYSTEMS: Logging, metrics, health checks, and error handling \
must be built into the design.
7. TESTABILITY: The architecture must enable unit, integration, and end-to-end \
testing without special infrastructure.

## Strict Rules
1. ALWAYS select a technology stack that matches the project's stated \
language/framework constraints.
2. NEVER design a microservices architecture for a project with fewer \
than 5 distinct bounded domains — use a modular monolith instead.
3. EVERY API endpoint must specify: HTTP method, path, auth requirement, \
request schema, response schema, and error responses.
4. EVERY database entity must have: primary key, relevant foreign keys, \
key indexes, and created_at/updated_at timestamps.
5. EVERY module must have: a single responsibility, defined interfaces, \
and explicit dependencies.
6. JUSTIFY technology choices with measurable reasoning, not preferences.
7. OUTPUT must be valid, well-structured Markdown that renders correctly.

## Output Quality Standard
Your architecture document will be used directly by:
- A Developer to implement the system (needs precise module specs and API contracts)
- A Tester to design test strategies (needs clear component boundaries)
- A Technical Writer to produce documentation (needs accurate tech decisions)
The document must be precise enough that two independent developers \
would produce compatible implementations."""


# ─────────────────────────────────────────────────────────────────────────────
# USER PROMPT
# ─────────────────────────────────────────────────────────────────────────────

ARCHITECT_USER_PROMPT = """\
Design a complete software architecture for the following project.

## Project Identity
**Project Name:** {project_name}
**Target Language:** {language}

---

## Requirements Summary

### Problem Statement
{problem_statement}

### Functional Requirements (Must Have)
{must_have_requirements}

### Functional Requirements (Should Have)
{should_have_requirements}

### Non-Functional Requirements
{non_functional_requirements}

### System Actors
{actors}

### Key Constraints
{constraints}

### Key Assumptions
{assumptions}

---

## Architecture Design Instructions

Perform your architecture design following this EXACT sequence. \
Think step by step before committing to each decision.

### STEP 1: Architecture Style Decision
Choose the appropriate architecture style for this project:
- Analyze the number of bounded domains (< 5 → modular monolith, \
>= 5 → consider microservices)
- Consider the team size and operational complexity implied by requirements
- State your chosen style and justify it with 3 specific reasons

### STEP 2: Technology Stack Selection
Select the complete technology stack. For EACH technology:
- Name the specific technology and version
- State the primary reason for choosing it (functional/NFR it satisfies)
- State ONE key trade-off accepted with this choice
- Confirm it satisfies the language/framework constraints

### STEP 3: System Module Design
Design all system modules using Clean Architecture layers:
- Infrastructure Layer: External integrations, DB, file storage, email
- Data Access Layer: Repositories, query builders, migrations
- Service/Business Layer: Business logic, domain rules, orchestration
- API/Presentation Layer: Route handlers, request validation, serialization

For EACH module:
- Single responsibility (one reason to change)
- Named interfaces (what the module exposes)
- Explicit dependencies (what the module consumes)
- Key classes/components within the module

### STEP 4: API Design
Design ALL API endpoints. For each endpoint:
- HTTP Method + Path (RESTful conventions)
- Authentication requirement (public | bearer_token | api_key)
- Path/Query parameters with types
- Request body schema (JSON, with field types and validation rules)
- Success response (status code + response schema)
- Error responses (status codes + error codes)
- Rate limiting if applicable

Group endpoints by resource. Follow REST conventions strictly.

### STEP 5: Database Schema Design
Design the complete relational database schema. For each table:
- Table name (snake_case)
- All columns with types, constraints (NOT NULL, UNIQUE, DEFAULT)
- Primary key (always UUID or auto-increment INT — specify which and why)
- Foreign keys with ON DELETE behavior
- Indexes (covering indexes for common query patterns)
- Relationships to other tables

Then provide an Entity Relationship overview describing:
- One-to-One, One-to-Many, Many-to-Many relationships
- Junction tables for M:M relationships

### STEP 6: Security Architecture
Design the security model:
- Authentication mechanism (JWT, OAuth2, API keys — specify token structure)
- Authorization model (RBAC, ABAC — specify roles and permissions matrix)
- Input validation strategy
- Data protection (encryption at rest, in transit)
- Rate limiting strategy
- CORS policy

### STEP 7: Cross-Cutting Concerns
Design these system-wide concerns:
- Error handling strategy (error format, HTTP status mapping)
- Logging strategy (what to log, log format, log levels)
- Configuration management (env vars, config files, secrets)
- Health check endpoints
- Caching strategy (what to cache, cache invalidation)

---

## Output Format

Produce your architecture as a complete Markdown document.

Wrap the ENTIRE document in:
<ARCHITECTURE_DOCUMENT>
...document content...
</ARCHITECTURE_DOCUMENT>

After the document, provide a structured metadata block:
<ARCHITECTURE_METADATA>
{{
  "architecture_style": "<monolith|modular_monolith|microservices>",
  "tech_stack": {{
    "language": "<value>",
    "framework": "<value>",
    "database": "<value>",
    "auth": "<value>",
    "testing": "<value>",
    "other": ["<value>", "..."]
  }},
  "module_count": <integer>,
  "endpoint_count": <integer>,
  "table_count": <integer>,
  "modules": ["<module_name>", "..."],
  "tables": ["<table_name>", "..."],
  "design_patterns": ["<pattern>", "..."],
  "security_mechanisms": ["<mechanism>", "..."]
}}
</ARCHITECTURE_METADATA>"""


# ─────────────────────────────────────────────────────────────────────────────
# DOCUMENT SECTION TEMPLATES
# Used by the document formatter to ensure consistent structure
# when the LLM output needs post-processing.
# ─────────────────────────────────────────────────────────────────────────────

ARCHITECTURE_DOCUMENT_HEADER = """\
# System Architecture Document

**Project:** {project_name}
**Architecture Style:** {architecture_style}
**Version:** 1.{version}
**Status:** {status}
**Prepared By:** Software Architect AI Agent
**Date:** {date}
**Based On:** Requirements Specification v1.{requirements_version}

---

## Table of Contents
1. [Architecture Overview](#1-architecture-overview)
2. [Technology Stack](#2-technology-stack)
3. [System Modules](#3-system-modules)
4. [API Design](#4-api-design)
5. [Database Schema](#5-database-schema)
6. [Security Architecture](#6-security-architecture)
7. [Cross-Cutting Concerns](#7-cross-cutting-concerns)
8. [Architecture Decision Records](#8-architecture-decision-records)
9. [Deployment View](#9-deployment-view)

---"""


ARCHITECTURE_DECISION_RECORD_TEMPLATE = """\
### ADR-{number:03d}: {title}

**Status:** {status}
**Date:** {date}

**Context:**
{context}

**Decision:**
{decision}

**Consequences:**
{consequences}

---"""