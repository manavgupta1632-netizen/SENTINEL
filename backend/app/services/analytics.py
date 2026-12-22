def analytics(db, demo):
    return dict(
        kinds=db.rows(
            "select kind,count(*) count from events e join sessions s on s.id=e.session join videos v on s.video=v.id where (v.demo<>0)=:d group by kind",
            d=demo,
        ),
        reviews=db.rows(
            "select e.status,count(*) count from events e join sessions s on s.id=e.session join videos v on s.video=v.id where (v.demo<>0)=:d group by e.status",
            d=demo,
        ),
    )
