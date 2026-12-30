CREATE DATABASE IF NOT EXISTS restaurant_db
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE restaurant_db;

CREATE TABLE IF NOT EXISTS plat (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(100) NOT NULL,
    prix DECIMAL(10,2) NOT NULL,
    disponible TINYINT(1) NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS table_resto (
    id INT AUTO_INCREMENT PRIMARY KEY,
    numero INT NOT NULL UNIQUE,
    places INT NOT NULL,
    statut ENUM('libre','reservee') NOT NULL DEFAULT 'libre'
);

CREATE TABLE IF NOT EXISTS reservation (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nom_client VARCHAR(100) NOT NULL,
    date_resa DATE NOT NULL,
    heure_resa TIME NOT NULL,
    nb_personnes INT NOT NULL,
    id_table INT NOT NULL,
    CONSTRAINT fk_reservation_table FOREIGN KEY (id_table)
        REFERENCES table_resto(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS commande (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_table INT NOT NULL,
    total DECIMAL(10,2) NOT NULL DEFAULT 0,
    statut_commande ENUM('en cours','terminee') NOT NULL DEFAULT 'en cours',
    payee TINYINT(1) NOT NULL DEFAULT 0,
    CONSTRAINT fk_commande_table FOREIGN KEY (id_table)
        REFERENCES table_resto(id)
);

CREATE TABLE IF NOT EXISTS commande_detail (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_commande INT NOT NULL,
    id_plat INT NOT NULL,
    quantite INT NOT NULL,
    CONSTRAINT fk_detail_commande FOREIGN KEY (id_commande)
        REFERENCES commande(id) ON DELETE CASCADE,
    CONSTRAINT fk_detail_plat FOREIGN KEY (id_plat)
        REFERENCES plat(id)
);

INSERT INTO table_resto (numero, places) VALUES
(1, 2), (2, 4), (3, 4), (4, 6), (5, 8);
INSERT INTO plat (id, nom, prix, disponible) VALUES
(1, 'Salade marocaine', 25.00, 1),
(2, 'Tajine poulet', 65.00, 1),
(3, 'Couscous', 55.00, 1),
(4, 'Jus orange', 15.00, 1),
(5, 'Sadj mixte', 85.00, 1),
(6, 'Steak sauce barbecue', 95.00, 1),
(7, 'Plateau du chef', 110.00, 1),
(8, 'Poulet grillé', 65.00, 1);
