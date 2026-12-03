#pragma once


class Player;

class Enemy : public IGameObject
{
public:
	Enemy() {}
	~Enemy() {}
	
	/*enum EnemyType
	{
		enemyType_lange,
		enemyType_merre,

	};*/
	
	enum EnAnimationClip
	{
		enAnimClip_Idle,
		enAnimClip_Walk,
		enAnimClip_Attack,
		enAnimClip_Death,

		enAnimClip_Num
	};
	
	
	bool Start()override;
	void Update();
	void Render(RenderContext& rc);

	void SetPosition(const Vector3& pos) { m_position = pos; }

	const Vector3& GetPosition() const{ return m_position; }
	
	void Damage(int damage);

	bool IsDead() const{ return m_hp <= 0; }

	//魔法の当たり判定に使う体の中心
	Vector3 GetBodyCenter() const { return m_position + Vector3(0.0f, m_bodyCenterHeight, 0.0f); }
	float GetBodyRadius() const { return m_bodyRadius; }

	//void SetType(EnemyType type) { m_type = type; }

	

protected:
	virtual void InitModel();

	void Chase();
	void Gravity();
	void Attack();
	void Shot();
	void UpdateState();
	void Turn();
	void CheckHit();
	Vector3 GetToPlayerXZ() const;
	//EnemyType m_type = enemyType_merre;

	enum States
	{
		state_Move,
		state_Attack,

	};

	ModelRender m_modelRender;
	CharacterController m_characterController;
	AnimationClip m_animationClips[enAnimClip_Num];
	Vector3 m_position;
	Vector3 m_moveSpeed;
	Quaternion m_rotation;

	Player* m_player = nullptr;

	int m_hp = 30;

	States m_state = state_Move;
	float m_distance = 300.0f;
	float m_walkSpeed = 200.0f;
	float m_attackRange = 80.0f;
	float m_hitRange = 100.0f;
	float m_attackInterval = 3.0f;
	float m_attackStopTime = 1.0f;
	float m_stateTimer = 0.0f;
	float m_cooldown = 1.5f;
	int m_attackDamage = 10;
	bool m_isHit = false;
	bool m_isShot = false;
	int m_killScore = 100;
	int m_totalBonusScore = 0;//クリア時にリザルトで追加するボーナススコアの合計
	int m_addBonusScore = 50;//敵を倒すごとに加算するボーナススコア
	//足元から体の中心まで
	float m_bodyCenterHeight = 110.0f;
	//魔法が当たる半径
	float m_bodyRadius = 85.0f;

	bool m_isDying = false;
	float m_deadTimer = 0.0f;


};

