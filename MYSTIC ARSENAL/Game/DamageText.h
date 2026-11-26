#pragma once
class DamageText:public IGameObject
{
public:

	bool Start() override;
	void Update() override;
	void Render(RenderContext& rc) override;

	// 表示する位置(ワールド座標)とダメージ量、とどめの一撃かどうか
	void Init(const Vector3& worldPos, int damage, bool isKill)
	{
		m_worldPos = worldPos;
		m_damage = damage;
		m_isKill = isKill;
	}

private:
	FontRender m_font;
	Vector3 m_worldPos;
	int   m_damage = 0;
	bool  m_isKill = false;
	bool  m_isVisible = true;
	float m_timer = 0.0f;
	float m_offsetX = 0.0f;

};

