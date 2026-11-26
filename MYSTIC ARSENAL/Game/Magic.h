#pragma once
class Magic : public IGameObject
{
public:
	Magic() {};
	~Magic() ;
	bool Start();
	void Update();
	void Render(RenderContext& rc);

	void SetPosition(const Vector3& pos)
	{
		m_position = pos;
	}
	void SetDirection(const Vector3& dir)
	{
		m_direction = dir;
		m_direction.Normalize();
	}

	void Explode();                    // 爆発してまわりの敵にダメージ

private:
	// from→to の移動中にステージ(壁・床)に当たるか調べる。当たったら hitPos に当たった位置を入れて true を返す。
	bool CheckHitStage(const Vector3& from, const Vector3& to, Vector3& hitPos) const;

	EffectEmitter* m_effect = nullptr;
	//ModelRender m_modelRender;
	Vector3 m_position;
	Vector3 m_direction = Vector3::AxisZ;
	float m_speed = 1500.0f;
	float m_lifeTimer = 0.0f;
	bool m_isHit = false;

	float m_collisionRadius = 10.0f;   // ステージとの当たり判定に使う球の半径

	float m_explodeRadius = 250.0f;    // 爆発の半径
	int   m_explodeDamage = 10;         // 1体あたりのダメージ

};

