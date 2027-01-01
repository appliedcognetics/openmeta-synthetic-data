CREATE SCHEMA sales;
CREATE TABLE sales.customers (customer_id integer PRIMARY KEY, company_name text NOT NULL, region text);
CREATE TABLE sales.orders (order_id integer PRIMARY KEY, customer_id integer REFERENCES sales.customers(customer_id), order_date date NOT NULL, revenue numeric(12,2), currency varchar(3));
INSERT INTO sales.customers VALUES (1,'Example North','East'),(2,'Example South','West');
INSERT INTO sales.orders VALUES (1001,1,'2026-11-01',145.50,'USD'),(1002,2,'2026-11-02',89.00,'USD');
CREATE VIEW sales.customer_revenue AS SELECT customer_id, sum(revenue) AS total_revenue FROM sales.orders GROUP BY customer_id;
