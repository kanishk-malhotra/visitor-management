CREATE DATABASE IF NOT EXISTS visitdb;
USE visitdb;

CREATE TABLE IF NOT EXISTS visits (
    id INT AUTO_INCREMENT PRIMARY KEY,
    date DATE,
    name VARCHAR(100),
    company VARCHAR(100),
    purpose VARCHAR(255),
    coming_from VARCHAR(255),
    going_back VARCHAR(255),
    last_visited VARCHAR(255),
    visit_date DATE,
    transport VARCHAR(100),
    materials VARCHAR(255),
    visitor_passport VARCHAR(100),
    truck_passport VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
