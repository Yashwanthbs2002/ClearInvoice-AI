# Safety rules and limits

All vendors and invoices in this project are made up. It is a learning project and is not used by a company.

## What protects the numbers

- Counts and amounts come from fixed SQL queries that have tests. The LLM never writes SQL.
- The LLM picks a tool and fills in its form. A value that is not on the list is refused.
- Code compares every number in an answer with the tool results and the question. An answer with another number is not shown.
- An answer that used no tool is not shown.
- Each name is checked first, so a typing mistake is not reported as zero invoices.

## What protects the data

- The API and the agent use a database user that can only read three tables.
- The API needs a key, and it listens only on the computer where the app runs.
- Passwords and keys are in .env, which is not on GitHub.
- The agent has no tool that can approve, change or delete an invoice.

## What is not solved

- The number check misses a right number in the wrong place, and a number written as a word. It also accepts a wrong number that the user wrote in the question.
- The exam has only 27 questions. The questions and the rules have the same author, so a good score does not prove that the agent is always right.
- The exam checks tools, numbers and some phrases. It cannot judge every sentence. In the first run it accepted an answer that said "I do not know that name" about a known brand. It was found by reading the answers, and now the exam checks for it.
- The LLM can give a different answer to the same question on another day.
- There is one API key and one password for everybody. There are no user accounts. The daily question limit is for all visitors together, and it starts again when the app restarts.
- Questions and tool results go to Google Gemini.

## Before real data could be used

- Written permission from the manager and the IT team, also for sending data to an outside AI service.
- A paid AI plan with suitable data terms, because free plans can have different rules for the use of data.
- User accounts, a log of who asked what, and a rule for how long data is kept.
