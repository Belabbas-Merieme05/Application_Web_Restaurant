USE restaurant_db;
-- Remet les 4 plats d'origine et ajoute 4 nouveaux plats (peut être exécuté plusieurs fois sans problème)
INSERT INTO plat (id, nom, prix, disponible) VALUES
(1, 'Salade marocaine', 25.00, 1),
(2, 'Tajine poulet', 65.00, 1),
(3, 'Couscous', 55.00, 1),
(4, 'Jus orange', 15.00, 1),
(5, 'Sadj mixte', 85.00, 1),
(6, 'Steak sauce barbecue', 95.00, 1),
(7, 'Plateau du chef', 110.00, 1),
(8, 'Poulet grillé', 65.00, 1)
ON DUPLICATE KEY UPDATE nom = VALUES(nom), prix = VALUES(prix);
