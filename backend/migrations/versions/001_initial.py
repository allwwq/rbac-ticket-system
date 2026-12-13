from alembic import op
from schema import statements, TABLES
revision = "001"
down_revision = None

def upgrade():
    for sql in statements(op.get_bind().dialect.name=="postgresql"):
        op.execute(sql)

def downgrade():
    for table in reversed(TABLES):
        op.drop_table(table)
