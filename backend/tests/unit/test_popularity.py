from app.recommendation.popularity import get_popular_items


def test_popular_items_ordered_desc(db_session, sample_items):
    results = get_popular_items(db_session, limit=10)
    scores = [score for _, score in results]
    assert scores == sorted(scores, reverse=True)
    # highest popularity item (React, 80.0) should be first with normalized score 1.0
    assert results[0][0].title == "React for Beginners"
    assert results[0][1] == 1.0


def test_popular_items_filtered_by_category(db_session, sample_items):
    results = get_popular_items(db_session, limit=10, category="Software Engineering")
    assert all(item.category == "Software Engineering" for item, _ in results)
    assert len(results) == 2


def test_popular_items_empty_catalog(db_session):
    results = get_popular_items(db_session, limit=10)
    assert results == []
