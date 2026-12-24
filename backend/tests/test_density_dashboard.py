import csv
import io

from fastapi.testclient import TestClient

from backend.app.api.main import create


def test_density_dashboard_and_export(tmp_path):
    path = tmp_path / "reports/v13/holdout/density.csv"
    route = "/api/benchmarks/density"
    with TestClient(create(tmp_path)) as client:
        assert client.get(route).json() == []
        assert client.get(route + ".csv").status_code == 404
        path.parent.mkdir(parents=True, exist_ok=True)
        header = "scene,mode,mean_boxes,box_recall,tp,fp,fn,visits,switches,private\n"
        a = "MOT20-01,standard,7.5,0.45,2,1,3,5,3,hidden\n"
        b = a.replace("standard", "crop")
        path.write_text(header + a + b)
        rows = client.get(route).json()
        assert len(rows) == 2
        assert rows[0]["f1"] == 0.5 and "private" not in rows[0]
        response = client.get(route + ".csv")
        assert response.status_code == 200
        assert "hidden" not in response.text
        assert len(list(csv.DictReader(io.StringIO(response.text)))) == 2
        for invalid in [
            a,
            a + a,
            a + b.replace("7.5", "NaN"),
            a + b.replace("7.5", "8"),
            a + b.replace("MOT20-01", "=formula"),
            a + b.replace("0.45", "1.2"),
        ]:
            path.write_text(header + invalid)
            assert client.get(route).status_code == 422
            assert client.get(route + ".csv").status_code == 422
