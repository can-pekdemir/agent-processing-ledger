# Agent Processing Ledger, explained simply

## The problem

More and more people let an AI assistant work in their email, files and chat. To do that, the assistant uses "connectors": small programs that let it search your inbox, open documents or send messages.

While it works, the assistant reads information about other people: names, email addresses, phone numbers, bank account numbers. European privacy law (the GDPR) says an organisation must keep a list of what personal information it handles, why, and who it shares it with. It must also be able to show that this list is true.

With an AI assistant, that is hard. Nobody knows in advance exactly what it will read. That depends on what you ask it, and on what it finds.

## What this tool does

The Agent Processing Ledger is like a **logbook** that keeps itself.

Every time the assistant uses a connector, the logbook writes down a short line, for example:

> *15 December, 20:04: the mail connector was searched for the purpose "client audit". The result contained 3 email addresses and 1 bank account number. The result was passed on to the company that runs the AI model.*

It writes down **what kind** of information was involved and **how many** items. It never writes down the information itself: no names, no addresses, no numbers. So the logbook does not become a new privacy risk.

Each line is sealed with a kind of digital fingerprint that depends on the line before it. If someone later deletes or changes a line, the fingerprints no longer match, and a simple check shows it.

From the logbook, the tool drafts the paperwork that privacy law asks for. That includes the "record of processing activities" and a first check of whether a deeper privacy risk assessment is needed.

## An everyday example

Imagine a small consultancy that lets an assistant prepare client reports from its mailbox. After a month, the privacy officer opens the draft report and sees:

- which connectors were used, and for which purposes;
- that bank account numbers turned up in the mailbox searches;
- that some work ran without a stated purpose, and should not have.

That is a starting point based on what actually happened, not on guesses.

## What it does not do

- It does **not** stop or change anything the assistant does. It only records. (The companion tool, the Sensitivity Policy Enforcer, is the one that can block or hide things.)
- It does **not** catch everything. It recognises things like email addresses, phone numbers and bank account numbers well, but it can miss things and it sometimes counts things that are not personal data. Names are only recognised with an optional extra component.
- It does **not** fill in what cannot be observed, such as how long data is kept or the legal basis. Those parts stay empty for a person to complete.
- It is **not** legal advice and **not** a guarantee of compliance.
- It only works in AI apps that let add-ons watch the assistant's actions. Today that is Claude Code. It does not cover the web or phone versions of an assistant.

## Status

This is an **early experimental version** (0.1.0). It has passed its own tests, but it has not yet been tested in real organisations. Try it, and do not rely on it alone.

## More information

- Code and instructions: <https://github.com/can-pekdemir/agent-processing-ledger>
- Scientific paper: in the `paper/` folder of the same project
- Author: Can Pekdemir, Pekventures B.V.

*This text is licensed under CC BY 4.0.*
