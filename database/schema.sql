-- SQL schema for users, accounts, and transactions tables

CREATE TABLE users (
    user_id VARCHAR(36) PRIMARY KEY,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    income INT,
    ssn VARCHAR(15)
);

CREATE TABLE accounts (
    account_id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36),
    account_number VARCHAR(34),
    balance INT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE transactions (
    transaction_id VARCHAR(36) PRIMARY KEY,
    account_id VARCHAR(36),
    amount INT,
    timestamp TIMESTAMP,
    type VARCHAR(10),
    suspicious BOOLEAN,
    FOREIGN KEY (account_id) REFERENCES accounts(account_id)
);
