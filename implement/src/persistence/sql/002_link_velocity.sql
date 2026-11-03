-- PND-017: velocidade desconhecida somente para bombas; preserva a migração 001.
-- Valida também os registros existentes; falha sem corrigir/apagar dados silenciosamente.
ALTER TABLE aq_private.hydraulic_link_results
 ADD CONSTRAINT hydraulic_link_velocity_required
 CHECK (link_type = 'Pump' OR velocity_ms IS NOT NULL);
