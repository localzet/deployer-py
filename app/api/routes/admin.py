from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.deps import get_db
from app.db.models import Project, BuildLog, PortainerBinding

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def admin_home(db: AsyncSession = Depends(get_db)):
	projects_count = (await db.execute(select(func.count()).select_from(Project))).scalar_one()
	bindings_count = (await db.execute(select(func.count()).select_from(PortainerBinding))).scalar_one()
	builds_count = (await db.execute(select(func.count()).select_from(BuildLog))).scalar_one()

	result = await db.execute(select(BuildLog).order_by(BuildLog.created_at.desc()).limit(10))
	recent_builds = list(result.scalars().all())

	html_rows = []
	for b in recent_builds:
		status_color = "#28a745" if b.status == "success" else ("#dc3545" if b.status == "failed" else "#6c757d")
		log_link = f"/api/builds/{b.id}/log"
		project_id = b.project_id if b.project_id is not None else "-"
		html_rows.append(
			f"<tr>"
			f"<td>{b.id}</td>"
			f"<td>{project_id}</td>"
			f"<td><span style='color:{status_color};font-weight:600'>{b.status}</span></td>"
			f"<td>{b.branch or '-'}</td>"
			f"<td>{(b.commit_sha or '-')[:7]}</td>"
			f"<td>{b.created_at}</td>"
			f"<td><a href='{log_link}' target='_blank'>log</a></td>"
			f"</tr>"
		)
	rows_html = "".join(html_rows) if html_rows else '<tr><td colspan="7" style="color:#777">No builds yet</td></tr>'

	html = f"""
	<!DOCTYPE html>
	<html>
	<head>
		<meta charset="utf-8" />
		<meta name="viewport" content="width=device-width, initial-scale=1" />
		<title>Admin · Localzet Deployer</title>
		<style>
			body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 40px; background: #f5f5f5; }}
			.container {{ max-width: 1000px; margin: 0 auto; background: #fff; padding: 32px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.08); }}
			h1 {{ margin-top: 0; }}
			.stats {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin: 16px 0 24px; }}
			.card {{ background:#fafafa; border:1px solid #eee; border-radius:8px; padding:16px; }}
			.card h3 {{ margin: 0 0 8px; font-size: 14px; color:#666; text-transform: uppercase; letter-spacing: .06em; }}
			.card .num {{ font-size: 28px; font-weight: 700; color: #333; }}
			table {{ width: 100%; border-collapse: collapse; background: #fff; }}
			th, td {{ padding: 10px 12px; border-bottom: 1px solid #eee; text-align: left; font-size: 14px; }}
			th {{ background: #f9fafb; font-weight: 600; color: #444; }}
			.toolbar a {{ display:inline-block; margin-right:10px; padding:8px 12px; background:#007bff; color:#fff; border-radius:6px; text-decoration:none; }}
			.toolbar a:hover {{ background:#0056b3; }}
		</style>
	</head>
	<body>
		<div class="container">
			<h1>Admin · Localzet Deployer</h1>
			<div class="toolbar">
				<a href="/docs" target="_blank">OpenAPI Docs</a>
				<a href="/redoc" target="_blank">ReDoc</a>
			</div>
			<div class="stats">
				<div class="card"><h3>Projects</h3><div class="num">{projects_count}</div></div>
				<div class="card"><h3>Bindings</h3><div class="num">{bindings_count}</div></div>
				<div class="card"><h3>Builds</h3><div class="num">{builds_count}</div></div>
			</div>

			<h2 style="margin-top:8px">Recent builds</h2>
			<table>
				<thead>
					<tr>
						<th>ID</th>
						<th>Project</th>
						<th>Status</th>
						<th>Branch</th>
						<th>Commit</th>
						<th>Created</th>
						<th>Log</th>
					</tr>
				</thead>
				<tbody>
					{rows_html}
				</tbody>
			</table>
		</div>
	</body>
	</html>
	"""
	return HTMLResponse(content=html)
